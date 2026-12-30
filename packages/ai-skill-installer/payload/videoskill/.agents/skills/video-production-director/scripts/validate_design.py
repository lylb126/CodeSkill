"""Structural design gate; human/agent observation and evidence still required."""
import argparse
import json
import subprocess
from pathlib import Path

DIMS = ("story_continuity", "pacing_budget", "video_language", "speech_visual_design")


def validate(book, gate, stage):
    errors = []
    def need(condition, message):
        if not condition:
            errors.append(message)
    def present(value):
        return isinstance(value, str) and bool(value.strip())
    def positive(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    def frame(value):
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0

    fps, duration = book.get("fps"), book.get("duration_seconds")
    profile = gate.get("profile", {})
    cap, hold_limit = profile.get("max_duration_seconds"), profile.get("long_hold_review_frames")
    need(positive(fps) and positive(duration), "fps and duration required")
    need(positive(cap) and positive(duration) and duration <= cap, "duration over cap or missing budget")
    need(frame(hold_limit) and hold_limit > 0, "long-hold review threshold required")
    progress_limit = profile.get("long_progress_review_frames")
    need(frame(progress_limit) and progress_limit > 0, "long-action review threshold required")
    need(present(profile.get("threshold_rationale")), "explain project-specific timing threshold")
    audio = profile.get("planned_audio")
    need(audio in ("none", "speech", "music", "mixed", "other"), "planned audio type required")

    shots = book.get("shots", [])
    need(bool(shots), "no shots")
    cursor = 0
    seen = set()
    for i, shot in enumerate(shots):
        tag = shot.get("id", "shot " + str(i))
        need(present(tag) and tag not in seen, f"{tag}: missing/duplicate shot id")
        seen.add(tag)
        for field in ("purpose", "new_information", "visual_evidence", "link_from_previous", "motivation_to_next"):
            need(present(shot.get(field)), f"{tag}: missing {field} (explain opening/closing where appropriate)")
        start, end = shot.get("start_frame"), shot.get("end_frame_exclusive")
        if not (frame(start) and frame(end) and end > start):
            errors.append(f"{tag}: invalid frame range")
            continue
        need(start == cursor, f"{tag}: timeline gap/overlap")
        cursor = end
        segments = shot.get("segments", [])
        need(bool(segments), f"{tag}: no action/hold timeline")
        segment_cursor = start
        for j, seg in enumerate(segments):
            label = f"{tag}/segment{j+1}"
            a, b = seg.get("start_frame"), seg.get("end_frame_exclusive")
            if not (frame(a) and frame(b) and b > a):
                errors.append(f"{label}: invalid frame range")
                continue
            need(a == segment_cursor and b <= end, f"{label}: gap/overlap or outside shot")
            segment_cursor = b
            kind = seg.get("kind")
            need(kind in ("progress", "hold"), f"{label}: idle/decorative-only/unknown interval")
            need(present(seg.get("purpose")), f"{label}: no editorial purpose")
            if kind == "progress":
                need(present(seg.get("observable_change")), f"{label}: no observable story/action change")
                if frame(progress_limit) and b-a > progress_limit:
                    need(seg.get("long_progress_review") == "pass" and present(seg.get("long_progress_evidence")),
                         f"{label}: long action/transition not reviewed against shorter alternative")
            if kind == "hold":
                need(present(seg.get("hold_justification")), f"{label}: no reading/meaning/emotion reason")
                if frame(hold_limit) and b-a > hold_limit:
                    need(seg.get("long_hold_review") == "pass" and present(seg.get("long_hold_evidence")),
                         f"{label}: long hold not reviewed")
        need(segment_cursor == end, f"{tag}: uncovered time in shot")
    if positive(fps) and positive(duration):
        need(abs(cursor / fps - duration) <= 0.5 / fps, "total frame count disagrees with duration")

    def check_dims(section, label):
        for dim in DIMS:
            rec = section.get(dim, {})
            allowed = rec.get("status") == "pass" or (dim == "speech_visual_design" and audio == "none" and rec.get("status") == "not_applicable")
            need(allowed and present(rec.get("evidence")), f"{label}: {dim} not passed or lacks evidence")

    check_dims(gate.get("plan", {}), "plan")
    if stage == "production":
        animatic = gate.get("animatic", {})
        need(present(animatic.get("artifact")), "animatic missing")
        need(animatic.get("continuous_playback_observed") is True, "continuous playback not observed")
        need(present(animatic.get("reviewer")), "animatic reviewer missing")
        observed_duration = animatic.get("duration_seconds")
        need(positive(observed_duration) and positive(duration) and positive(fps) and abs(observed_duration-duration) <= 0.5/fps,
             "animatic duration not aligned with design")
        check_dims(animatic, "animatic")
    return errors


def verify_animatic_file(gate_path, gate, book):
    """Require a durable actual preview and measure it; not a quality detector."""
    artifact = gate.get("animatic", {}).get("artifact", "")
    if not isinstance(artifact, str) or not artifact.strip():
        return ["animatic artifact path missing"]
    path = Path(artifact)
    if not path.is_absolute():
        path = gate_path.parent / path
    if not path.is_file() or path.stat().st_size == 0:
        return ["animatic file missing or empty"]
    try:
        raw = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
        ], text=True, stderr=subprocess.STDOUT)
        probe = json.loads(raw)
        if not any(stream.get("codec_type") == "video" for stream in probe.get("streams", [])):
            return ["animatic has no video stream"]
        if gate["profile"]["planned_audio"] != "none" and not any(
                stream.get("codec_type") == "audio" for stream in probe.get("streams", [])):
            return ["planned audio missing in rendered animatic"]
        actual = float(probe["format"]["duration"])
        if abs(actual - book["duration_seconds"]) > max(0.5 / book["fps"], 0.03):
            return ["measured animatic duration differs from design"]
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        return ["animatic media probe unavailable/failed; cannot confirm rendered artifact"]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shotbook", type=Path)
    parser.add_argument("gate", type=Path)
    parser.add_argument("--stage", choices=("plan", "production"), required=True)
    args = parser.parse_args()
    book = json.loads(args.shotbook.read_text(encoding="utf-8"))
    gate = json.loads(args.gate.read_text(encoding="utf-8"))
    errors = validate(book, gate, args.stage)
    if not errors and args.stage == "production":
        errors.extend(verify_animatic_file(args.gate, gate, book))
    if errors:
        for error in errors:
            print("BLOCK:", error)
        return 1
    print("PASS: structural gate and recorded review evidence; does not independently prove creative quality.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
