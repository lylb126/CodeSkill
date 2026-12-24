"""Synthetic work-item service. Stable person identity is distinct from display name."""
def queue_groups(events):
    groups = {}
    for e in events:
        if e['kind'] == 'urgent':
            groups.setdefault(e['person'], []).append(e['id'])
    return {k: sorted(v) for k, v in groups.items()}

def activity_groups(events):
    return {e['id']: [e['id']] for e in events if e['kind'] == 'urgent'}

def resolve(events, person, confirmed, authorized):
    # Return remaining item IDs, preserving items not processed.
    return sorted(e['id'] for e in events if e['person'] != person)
