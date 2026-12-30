#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');

const PACKAGE_ROOT = path.resolve(__dirname, '..');
const SOURCES = {
  codeskill: path.join(PACKAGE_ROOT, 'payload', 'codeskill'),
  videoskill: path.join(PACKAGE_ROOT, 'payload', 'videoskill')
};

function usage() {
  console.log(\`Usage:
  npx ai-skill-installer [init] [options]

Options:
  --target <dir>       Target project directory (default: current directory)
  --only <list>        Comma-separated: codeskill,videoskill (default: both)
  --force              Replace files owned by this installer
  --dry-run            Show changes without writing
  --self-test          Run installer self-tests
  --help               Show this help

The installer preserves existing files by default. Conflicts are reported and
must be resolved explicitly with --force or manually.\`);
}

function parseArgs(argv) {
  const out = { target: process.cwd(), only: ['codeskill', 'videoskill'], force: false, dryRun: false, selfTest: false };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') out.help = true;
    else if (arg === '--force') out.force = true;
    else if (arg === '--dry-run') out.dryRun = true;
    else if (arg === '--self-test') out.selfTest = true;
    else if (arg === '--target') out.target = argv[++i] || '';
    else if (arg === '--only') out.only = (argv[++i] || '').split(',').map(x => x.trim()).filter(Boolean);
    else if (arg === 'init') out.init = true;
    else throw new Error(\`Unknown argument: \${arg}\`);
  }
  return out;
}

function walk(dir) {
  const result = [];
  if (!fs.existsSync(dir)) return result;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    result.push(full);
    if (entry.isDirectory()) result.push(...walk(full));
  }
  return result;
}

function sameFile(a, b) {
  if (!fs.existsSync(a) || !fs.existsSync(b)) return false;
  const sa = fs.statSync(a); const sb = fs.statSync(b);
  if (!sa.isFile() || !sb.isFile() || sa.size !== sb.size) return false;
  return fs.readFileSync(a).equals(fs.readFileSync(b));
}

function nameIsRootAgents(source, relative) {
  return source === SOURCES.codeskill && relative === 'AGENTS.md';
}

function copyTree(source, target, state) {
  for (const sourcePath of walk(source)) {
    const relative = path.relative(source, sourcePath);
    const targetPath = path.join(target, relative);
    const sourceStat = fs.statSync(sourcePath);
    if (sourceStat.isDirectory()) {
      if (!state.dryRun) fs.mkdirSync(targetPath, { recursive: true });
      continue;
    }
    if (nameIsRootAgents(source, relative)) continue;
    if (fs.existsSync(targetPath)) {
      if (sameFile(sourcePath, targetPath)) { state.unchanged += 1; continue; }
      state.conflicts.push(path.relative(state.project, targetPath));
      if (!state.force) continue;
    }
    if (!state.dryRun) {
      fs.mkdirSync(path.dirname(targetPath), { recursive: true });
      fs.copyFileSync(sourcePath, targetPath);
    }
    state.written += 1;
  }
}

function install(options) {
  const project = path.resolve(options.target || process.cwd());
  const state = { project, force: options.force, dryRun: options.dryRun, written: 0, unchanged: 0, conflicts: [] };
  if (!options.dryRun) fs.mkdirSync(project, { recursive: true });
  const selected = options.only.length ? options.only : ['codeskill', 'videoskill'];
  for (const name of selected) {
    if (!SOURCES[name]) throw new Error(\`Unknown skill set: \${name}\`);
  }
  for (const name of selected) copyTree(SOURCES[name], project, state);
  if (selected.includes('codeskill')) {
    const targetAgents = path.join(project, 'AGENTS.md');
    const sourceAgents = path.join(SOURCES.codeskill, 'AGENTS.md');
    if (!fs.existsSync(targetAgents)) {
      if (!state.dryRun) {
        fs.mkdirSync(path.dirname(targetAgents), { recursive: true });
        fs.copyFileSync(sourceAgents, targetAgents);
      }
      state.written += 1;
    } else if (!sameFile(sourceAgents, targetAgents)) {
      state.conflicts.push('AGENTS.md');
      if (state.force) {
        if (!state.dryRun) fs.copyFileSync(sourceAgents, targetAgents);
        state.written += 1;
      }
    } else state.unchanged += 1;
  }
  console.log(\`\${options.dryRun ? '[dry-run] ' : ''}Skill sets: \${selected.join(', ')}\`);
  console.log(\`Written: \${state.written}; unchanged: \${state.unchanged}; conflicts: \${state.conflicts.length}\`);
  if (state.conflicts.length) {
    console.error('Conflicts:');
    for (const file of state.conflicts) console.error(\`  - \${file}\`);
    console.error(options.force ? 'Force mode replaced conflicting files.' : 'Re-run with --force only after reviewing these files.');
    if (!options.force) process.exitCode = 2;
  }
  return state;
}

function selfTest() {
  const os = require('node:os');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ai-skill-installer-'));
  try {
    const first = install({ target: tmp, only: ['codeskill', 'videoskill'], force: false, dryRun: false });
    if (!fs.existsSync(path.join(tmp, 'AGENTS.md'))) throw new Error('AGENTS.md missing');
    if (!fs.existsSync(path.join(tmp, '.agents', 'skills', 'video-production-director', 'SKILL.md'))) throw new Error('VideoSkill missing');
    const original = fs.readFileSync(path.join(tmp, 'AGENTS.md'));
    fs.writeFileSync(path.join(tmp, 'AGENTS.md'), Buffer.from('# existing project rules\n'));
    const second = install({ target: tmp, only: ['codeskill'], force: false, dryRun: false });
    if (!second.conflicts.includes('AGENTS.md')) throw new Error('Conflict not detected');
    if (!fs.readFileSync(path.join(tmp, 'AGENTS.md')).equals(Buffer.from('# existing project rules\n'))) throw new Error('Conflict was overwritten');
    const dryRunTarget = path.join(tmp, 'dry-run-target');
    install({ target: dryRunTarget, only: ['codeskill'], force: false, dryRun: true });
    if (fs.existsSync(dryRunTarget)) throw new Error('Dry-run created target directory');
    const forced = install({ target: tmp, only: ['codeskill'], force: true, dryRun: false });
    if (!forced.conflicts.includes('AGENTS.md')) throw new Error('Force conflict was not reported');
    if (!sameFile(path.join(SOURCES.codeskill, 'AGENTS.md'), path.join(tmp, 'AGENTS.md'))) throw new Error('Force mode did not replace AGENTS.md');
    process.exitCode = 0;
    console.log('Self-test passed.');
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

try {
  const options = parseArgs(process.argv.slice(2));
  if (options.help) { usage(); process.exit(0); }
  if (options.selfTest) selfTest();
  else install(options);
} catch (error) {
  console.error(\`Error: \${error.message}\`);
  process.exitCode = 1;
}
