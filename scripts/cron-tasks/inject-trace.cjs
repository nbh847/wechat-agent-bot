// Only macOS: preload before CLI imports; emit metadata, never content or arguments.
const fs = require('node:fs');
const fsp = require('node:fs/promises');
const {registerHooks, syncBuiltinESMExports} = require('node:module');
const {performance} = require('node:perf_hooks');
const path = require('node:path');
const logPath = process.env.WECHAT_INJECT_TRACE;
if (logPath) {
  const start = performance.now();
  const emit = (stage, event, fields = {}) => {
    try {
      fs.appendFileSync(logPath, JSON.stringify({ts:new Date().toISOString(),
        run_id:process.env.WECHAT_INJECT_RUN, task:process.env.WECHAT_INJECT_TASK,
        pid:process.pid, stage, event, elapsed_ms:+(performance.now()-start).toFixed(2), ...fields})+'\n', {mode:0o600});
    } catch {}
  };
  emit('node.preload', 'ready');
  let count = 0;
  try {
    registerHooks({load(url, context, next) {
      const moduleName = url.startsWith('node:') ? url
        : url.startsWith('file:') ? url.split('/').slice(-2).join('/') : '<non-file-module>';
      const t = performance.now();
      emit('module.load', 'started', {module:moduleName});
      try { return next(url, context); }
      finally { count++; emit('module.load', 'finished', {module:moduleName, duration_ms:+(performance.now()-t).toFixed(2)}); }
    }});
  } catch { emit('module.hooks', 'unavailable'); }
  const read = fs.readFileSync;
  const argumentFile = flag => {
    const index = process.argv.indexOf(flag);
    return index >= 0 && process.argv[index+1] ? path.resolve(process.argv[index+1]) : null;
  };
  const payloadFile = argumentFile('--file');
  const configFile = argumentFile('--config');
  fs.readFileSync = function(file, ...args) {
    const resolved = typeof file === 'string' ? path.resolve(file) : null;
    const stage = resolved === payloadFile && payloadFile ? 'cli.payload_read'
      : resolved === configFile && configFile ? 'cli.config_read' : null;
    if (!stage) return read.call(this, file, ...args);
    emit(stage, 'started');
    const t = performance.now();
    try { return read.call(this, file, ...args); }
    finally { emit(stage, 'finished', {duration_ms:+(performance.now()-t).toFixed(2)}); }
  };
  for (const operation of ['mkdir','chmod','writeFile','rename']) {
    const original = fsp[operation];
    fsp[operation] = async function(...args) {
      const file = operation === 'rename' ? String(args[1]).split('/').pop() : '';
      const job = /^inj_[A-Za-z0-9_-]+\.json$/.test(file) ? {job_id:file.slice(0,-5)} : {};
      emit('queue.'+operation, 'started', job);
      const t = performance.now();
      try { return await original.apply(this,args); }
      finally { emit('queue.'+operation, 'finished', {...job, duration_ms:+(performance.now()-t).toFixed(2)}); }
    };
  }
  syncBuiltinESMExports();
  process.on('exit', code => emit('node.exit', 'finished', {exit_code:code, modules:count}));
}
