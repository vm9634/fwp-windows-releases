// Windows-safe runner around untouched upstream frappe/esbuild (S6, zero upstream edits).
// Copies esbuild.js in-memory/to temp with minimal POSIX-slash & sequential-build fixes:
// 1. Normalizes backslashes for fast-glob and path.relative (LTR dist/css vs RTL dist/css-rtl).
// 2. Uses Windows-safe frappe-vue-style path matching and skips racing build-cleanup.
// 3. Serializes JS, LTR CSS, and RTL CSS passes + clears %TEMP%\apps to prevent postcss2 corruption.
// 4. Writes clean separated sites/assets/assets.json (LTR) and sites/assets/assets-rtl.json (RTL).
const fs = require("fs");
const os = require("os");
const path = require("path");
const Module = require("module");

const root = path.resolve(__dirname, "..");
const frappeEsbuildDir = path.join(root, "upstream", "frappe", "esbuild");
process.env.FRAPPE_BENCH_ROOT = root;

const norm = (p) => (typeof p === "string" ? p.replace(/\\/g, "/") : p);

function winSafeVueStylePlugin() {
  const { sites_path } = require(path.join(frappeEsbuildDir, "utils.js"));
  return {
    name: "frappe-vue-style",
    setup(build) {
      build.initialOptions.write = false;
      build.onEnd((result) => {
        if (!result.metafile || !result.outputFiles) return;
        const files = {};
        for (const [k, v] of Object.entries(result.metafile.outputs)) {
          if (k.endsWith(".js") && v.cssBundle) {
            files["/" + norm(k)] = v;
          }
        }
        const keys = new Set(Object.keys(files));
        for (let i = 0; i < result.outputFiles.length; i++) {
          const out = result.outputFiles[i];
          const assetPath = "/" + norm(path.relative(sites_path, out.path));
          const dir = path.dirname(out.path);
          if (out.path.endsWith(".js") && keys.has(assetPath)) {
            const baseName = path.basename(out.path.split(".bundle.")[0]);
            const cssIdx = result.outputFiles.findIndex((f) => {
              const fn = norm(f.path);
              return fn.endsWith(".css") && fn.includes(`/${baseName}.bundle.`);
            });
            if (cssIdx !== -1) {
              const cssData = JSON.stringify(result.outputFiles[cssIdx].text);
              out.contents = Buffer.from(`frappe.dom.set_style(${cssData});\n${out.text}`);
              result.outputFiles.splice(cssIdx, 1);
              if (cssIdx < i) i--;
              if (cssIdx > 0 && result.outputFiles[cssIdx - 1] && result.outputFiles[cssIdx - 1].path.endsWith(".css.map")) {
                result.outputFiles.splice(cssIdx - 1, 1);
                if (cssIdx - 1 < i) i--;
              }
            }
          }
          if (!fs.existsSync(dir)) {
            fs.mkdirSync(dir, { recursive: true });
          }
          fs.writeFileSync(out.path, out.contents);
        }
      });
    },
  };
}

const noopCleanupPlugin = { name: "build_cleanup", setup() {} };

// Clear stale postcss2 temp files, dist folders, and assets*.json
for (const sub of [
  path.join(os.tmpdir(), "apps"),
  path.join(root, "sites", "assets", "frappe", "dist"),
  path.join(root, "sites", "assets", "erpnext", "dist"),
  path.join(root, "sites", "assets", "india_compliance", "dist"),
  path.join(root, "sites", "assets", "hrms", "dist"),
  path.join(root, "sites", "assets", "lending", "dist"),
  path.join(root, "sites", "assets", "assets.json"),
  path.join(root, "sites", "assets", "assets-rtl.json"),
]) {
  if (fs.existsSync(sub)) {
    fs.rmSync(sub, { recursive: true, force: true });
  }
}

// Transform upstream esbuild.js cleanly in memory -> runtime/.esbuild_win.js (never modifies upstream!)
let src = fs.readFileSync(path.join(frappeEsbuildDir, "esbuild.js"), "utf8");
src = src
  .replace(
    'output_name.replace("/css/", "/css-rtl/")',
    'output_name.replace(/\\\\css\\\\/g, "\\\\css-rtl\\\\").replace("/css/", "/css-rtl/")'
  )
  .replace(
    'let asset_path = "/" + path.relative(sites_path, output);',
    'let asset_path = "/" + path.relative(sites_path, output).replace(/\\\\/g, "/");'
  )
  .replace(
    'return Promise.all([build, style_build, rtl_style_build]);',
    'return build.then(r1 => style_build.then(r2 => rtl_style_build.then(r3 => [r1, r2, r3])));'
  )
  // Actually serialize build_files / build_style_files / rtl_style_build so postcss2 temp files never collide
  .replace(
    /let build = build_files\(\{([\s\S]*?)\}\);\s*let style_build = build_style_files\(\{([\s\S]*?)\}\);\s*let rtl_style_build = build_style_files\(\{([\s\S]*?)\}\);\s*return .*?;/,
    `return (async () => {
      const r1 = await build_files({$1});
      const r2 = await build_style_files({$2});
      const r3 = await build_style_files({$3});
      return [r1, r2, r3];
    })();`
  );

// Intercept relative requires so generated runner resolves upstream esbuild helpers cleanly
const origLoad = Module._load;
Module._load = function (request, parent, isMain) {
  if (request === "./frappe-vue-style" || request.endsWith("frappe-vue-style")) {
    return winSafeVueStylePlugin();
  }
  if (request === "./build-cleanup" || request.endsWith("build-cleanup")) {
    return noopCleanupPlugin;
  }
  const mod = origLoad.apply(this, arguments);
  if (request === "fast-glob" && typeof mod === "function") {
    const wrapped = function (patterns, options) {
      const normPatterns = Array.isArray(patterns) ? patterns.map(norm) : norm(patterns);
      const normOpts = options && typeof options === "object" ? { ...options } : options;
      if (normOpts && Array.isArray(normOpts.ignore)) {
        normOpts.ignore = normOpts.ignore.map(norm);
      }
      return mod(normPatterns, normOpts);
    };
    Object.assign(wrapped, mod);
    return wrapped;
  }
  return mod;
};

// Always regenerate clean separated assets.json (LTR) and assets-rtl.json (RTL) on exit
process.on("exit", () => {
  const assetsDir = path.join(root, "sites", "assets");
  const ltr = {};
  const rtl = {};
  function scan(app, sub, isRtl) {
    const dir = path.join(assetsDir, app, "dist", sub);
    if (!fs.existsSync(dir)) return;
    for (const file of fs.readdirSync(dir)) {
      if (file.endsWith(".map")) continue;
      const m = file.match(/^(.+\.bundle)\.[^.]+\.(js|css)$/);
      if (!m) continue;
      const key = `${isRtl ? "rtl_" : ""}${m[1]}.${m[2]}`;
      const url = `/assets/${app}/dist/${sub}/${file}`;
      if (isRtl) rtl[key] = url;
      else ltr[key] = url;
    }
  }
  for (const app of ["frappe", "erpnext", "india_compliance", "hrms", "lending"]) {
    scan(app, "js", false);
    scan(app, "css", false);
    scan(app, "css-rtl", true);
  }
  fs.writeFileSync(path.join(assetsDir, "assets.json"), JSON.stringify(ltr, null, 4));
  fs.writeFileSync(path.join(assetsDir, "assets-rtl.json"), JSON.stringify(rtl, null, 4));
});

// Place transformed script inside upstream/frappe/esbuild? NO — keep upstream 100% untouched!
// Rewrite relative requires inside src to absolute paths pointing to upstream/frappe/esbuild/*
src = src.replace(/require\("\.\/([^"]+)"\)/g, (_, name) => `require(${JSON.stringify(path.join(frappeEsbuildDir, name))})`);
const tmpScript = path.join(root, "runtime", "fwp_esbuild_win.js");
fs.mkdirSync(path.dirname(tmpScript), { recursive: true });
fs.writeFileSync(tmpScript, src, "utf8");

// Ensure NODE_PATH includes upstream/frappe/node_modules
module.paths.unshift(path.join(root, "upstream", "frappe", "node_modules"));
process.env.NODE_PATH = path.join(root, "upstream", "frappe", "node_modules");
Module._initPaths();

process.chdir(path.join(root, "upstream", "frappe"));
require(tmpScript);
