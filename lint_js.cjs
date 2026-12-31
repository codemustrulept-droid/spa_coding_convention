#!/usr/bin/env node
/**
 * lint_js.cjs — semantic JavaScript checks for CONVENTION.md v6.x
 *
 * Called by lint_convention.py with a JSON payload on stdin; prints JSON on
 * stdout. Uses a real parser (tools/vendor/acorn.js) so that member
 * definitions, computed and quoted keys, Object.assign targets, optional
 * chaining and generator methods are all visible — things a regex scanner
 * cannot see.
 *
 * Payload:
 *   { files: [{name, code}], markupTokens, markupIds, declaredCssVars,
 *     vendorClasses: [{kind, name}], namespace, strictJs }
 * Output:
 *   { errors: [], warnings: [], namespaceFiles: [] }
 */
"use strict";

const fs = require("fs");
const path = require("path");

const acornPath = path.join(__dirname, "tools", "vendor", "acorn.js");
if (!fs.existsSync(acornPath)) {
  console.log(JSON.stringify({
    errors: [`tooling: ${acornPath} is missing — the JS checker cannot run, ` +
             `so nothing about the scripts has been verified`],
    warnings: [], namespaceFiles: [],
  }));
  process.exit(0);
}
const acorn = require(acornPath);

const JS_DOMAINS = ["jsCONST", "jsVAR", "jsFUNC", "jsMETHOD", "jsPROP", "jsCLASS"];
const NAME = "[a-z0-9]+(?:_[a-z0-9]+)*";
const JS_TOKEN = new RegExp(`^_(?:${JS_DOMAINS.join("|")})_${NAME}_$`);
const CSS_TOKEN = /^_(?:cssCLASS|cssID|cssVAR)_[a-z0-9]+(?:_[a-z0-9]+)*_$/;
const CSS_VAR = /^--_cssVAR_[a-z0-9]+(?:_[a-z0-9]+)*_$/;
const STORE_KEY = /^_store_[a-z0-9-]+_[a-z0-9-]+_$/;
const COPY_TOKEN = new RegExp(`^_copy_${NAME}_$`);
const TOKENISH = /_js[A-Za-z0-9_]*_|_css[A-Za-z0-9_]*_|_copy[A-Za-z0-9_]*_/g;
const HAS_LETTER = /\p{L}/u;
/* where user-facing, language-dependent text lands */
const TEXT_PROPS = new Set(["textContent", "innerText", "outerText", "innerHTML",
                            "outerHTML", "title", "placeholder", "alt", "ariaLabel"]);
const TEXT_ATTRS = new Set(["aria-label", "aria-description", "aria-placeholder",
                            "title", "placeholder", "alt"]);
const DIALOG_CALLS = new Set(["alert", "confirm", "prompt"]);
const TEXT_CALLS = new Set(["insertAdjacentText", "insertAdjacentHTML"]);
const DATA_MARKER = /^\s*data\s*$/i;
const SELECTOR_APIS = new Set(["querySelector", "querySelectorAll", "closest", "matches", "getElementById"]);
const KEYWORD_DOMAIN = { const: "jsCONST", let: "jsVAR", var: "jsVAR" };

let payload;
try {
  payload = JSON.parse(fs.readFileSync(0, "utf8") || "{}");
} catch (err) {
  console.log(JSON.stringify({ errors: [`tooling: unreadable payload (${err.message})`],
                               warnings: [], namespaceFiles: [] }));
  process.exit(0);
}

const files = payload.files || [];
const markupTokens = new Set(payload.markupTokens || []);
const markupIds = new Set(payload.markupIds || []);
const declaredCssVars = new Set(payload.declaredCssVars || []);
const vendorClasses = payload.vendorClasses || [];
const NAMESPACE = payload.namespace || "_jsVAR_app_";
const strictJs = Boolean(payload.strictJs);

const usedTokens = new Map();     // token -> files that mention it
const declaredTokens = new Map(); // token -> the file that brings it into existence
const copyKeys = new Map();          // key -> definition site (file::object)
const copyRefs = new Map();          // key -> [files that read it]
const errors = [];
const warnings = [];
const namespaceFiles = [];
const err = (m) => { if (!errors.includes(m)) errors.push(m); };
const warn = (m) => { if (!warnings.includes(m)) warnings.push(m); };

const isVendor = (name) =>
  vendorClasses.some((v) => (v.kind === "exact" ? name === v.name : name.startsWith(v.name)));

const domainOf = (token) => token.split("_")[1] || "";
const stemOf = (token) => token.slice(domainOf(token).length + 2, -1);

/* ── parsing ──────────────────────────────────────────────────────────── */

function parse(code) {
  const comments = [];
  const options = {
    ecmaVersion: "latest",
    allowHashBang: true,
    onComment: (block, text, start, end) => comments.push({ block, text, start, end }),
  };
  try {
    const ast = acorn.parse(code, { ...options, sourceType: "script" });
    return { ast, comments };
  } catch (first) {
    try {
      acorn.parse(code, { ...options, sourceType: "module" });
      return { moduleSyntax: true };
    } catch {
      return { syntaxError: first.message };
    }
  }
}

/** Generic ESTree walk. fn(node, parent) */
function walk(node, fn, parent = null) {
  if (!node || typeof node.type !== "string") return;
  fn(node, parent);
  for (const key of Object.keys(node)) {
    if (key === "type" || key === "start" || key === "end") continue;
    const value = node[key];
    if (Array.isArray(value)) {
      for (const child of value) if (child && typeof child.type === "string") walk(child, fn, node);
    } else if (value && typeof value.type === "string") {
      walk(value, fn, node);
    }
  }
}

function keyName(node) {
  if (!node) return null;
  if (node.type === "Identifier") return node.name;
  if (node.type === "PrivateIdentifier") return node.name;
  if (node.type === "Literal" && typeof node.value === "string") return node.value;
  return null;
}

function hasDataMarker(declarator, comments) {
  const limit = declarator.init ? declarator.init.start : declarator.end;
  return comments.some((c) => DATA_MARKER.test(c.text) && c.start >= declarator.start && c.end <= limit);
}

function ownedObjectLiteral(init) {
  if (!init) return null;
  if (init.type === "ObjectExpression") return init;
  if (init.type === "CallExpression" && init.callee.type === "MemberExpression") {
    const target = init.callee.object;
    const method = keyName(init.callee.property);
    if (target.type === "Identifier" && target.name === "Object" &&
        ["freeze", "assign", "seal", "create"].includes(method)) {
      const literal = init.arguments.find((arg) => arg && arg.type === "ObjectExpression");
      if (literal) return literal;
    }
  }
  return null;
}

/* ── per-file analysis ────────────────────────────────────────────────── */

const declaredByFile = new Map();   // name -> [files]
const stems = new Map();            // stem -> Set(domains)

for (const file of files) {
  const fileLabel = file.name;
  const parsed = parse(file.code);

  if (parsed.syntaxError) {
    err(`js: ${fileLabel} does not parse: ${parsed.syntaxError}`);
    continue;
  }
  if (parsed.moduleSyntax) {
    err(`js: ${fileLabel} uses module syntax (import/export) — every file is a classic ` +
        `script, ordered by index.html (§6.2)`);
    continue;
  }

  const { ast, comments } = parsed;
  const dataHolders = new Set();
  const ownObjects = new Set([NAMESPACE]);
  const checkedLiterals = new Set();     // ObjectExpression nodes already examined
  const definedMembers = new Set();      // member tokens this file brings into existence

  /* module scope = program level + the body of the file's IIFE, if any */
  const programStatements = ast.body.filter((s) => !(s.type === "ExpressionStatement" && s.directive));
  let moduleStatements = programStatements;
  if (programStatements.length === 1 && programStatements[0].type === "ExpressionStatement") {
    const call = programStatements[0].expression;
    if (call && call.type === "CallExpression" &&
        ["ArrowFunctionExpression", "FunctionExpression"].includes(call.callee.type) &&
        call.callee.body.type === "BlockStatement") {
      moduleStatements = call.callee.body.body;
    }
  }
  const moduleNodes = new Set(moduleStatements);

  /* the copy section: an object literal whose keys are _copy_ tokens */
  const copySections = [];
  for (const statement of moduleStatements) {
    if (statement.type !== "VariableDeclaration") continue;
    for (const declarator of statement.declarations) {
      if (declarator.id.type !== "Identifier" || !declarator.init) continue;
      const literal = ownedObjectLiteral(declarator.init);
      if (!literal) continue;
      const hasCopyKey = literal.properties.some((prop) =>
        prop.type === "Property" && COPY_TOKEN.test(keyName(prop.key) || ""));
      if (hasCopyKey) copySections.push({ name: declarator.id.name, declarator, literal, statement });
    }
  }
  const copyLiterals = new Set(copySections.map((section) => section.literal));
  const copyObjectNames = new Set(copySections.map((section) => section.name));

  if (copySections.length > 1) {
    err(`js: ${fileLabel} declares ${copySections.length} copy sections — user-facing text has ` +
        `exactly one definition section per file`);
  }
  if (copySections.length) {
    const section = copySections[0];
    if (!section.name.includes("copy")) {
      err(`js: ${fileLabel} names its copy section '${section.name}' — the name must contain ` +
          `'copy' so the definition is greppable (e.g. _jsCONST_page_copy_)`);
    }
    const firstBinding = moduleStatements.find((statement) =>
      statement.type === "VariableDeclaration" || statement.type === "FunctionDeclaration" ||
      statement.type === "ClassDeclaration");
    if (firstBinding !== section.statement) {
      err(`js: ${fileLabel} must declare its copy section first, before any other binding — ` +
          `text is a definition, not something found halfway down the file`);
    }
  }

  for (const section of copySections) {
    const localeSets = [];
    for (const property of section.literal.properties) {
      if (property.type !== "Property") continue;
      const key = keyName(property.key);
      if (!COPY_TOKEN.test(key || "")) {
        err(`js: ${fileLabel} copy entry '${key}' — keys are _copy_snake_name_ tokens so every ` +
            `translatable string is greppable`);
        continue;
      }
      if (copyKeys.has(key) && copyKeys.get(key).file !== fileLabel) {
        err(`js: ${key} is defined in ${copyKeys.get(key).file} and again in ${fileLabel} — ` +
            `one copy entry, project-wide`);
      }
      copyKeys.set(key, { file: fileLabel, object: section.name });

      const value = property.value;
      if (value.type === "Literal" && typeof value.value === "string") {
        if (!value.value.trim()) err(`js: ${fileLabel} ${key} is an empty string`);
        continue;
      }
      if (value.type === "ObjectExpression") {
        const locales = [];
        for (const entry of value.properties) {
          const locale = keyName(entry.key);
          if (!locale || entry.value.type !== "Literal" || typeof entry.value.value !== "string") {
            err(`js: ${fileLabel} ${key} — a locale map is ` +
                `{ en: "…", es: "…" } with string values`);
            continue;
          }
          locales.push(locale);
        }
        localeSets.push(locales.sort().join(","));
        continue;
      }
      err(`js: ${fileLabel} ${key} must be a string, or a locale map of strings`);
    }
    if (localeSets.length && new Set(localeSets).size > 1) {
      err(`js: ${fileLabel} copy section has inconsistent locales across entries ` +
          `(${[...new Set(localeSets)].join(" vs ")}) — a locale present in one entry must be ` +
          `present in every entry`);
    }
  }

  const header = comments
    .filter((c) => ast.body.length && c.end <= ast.body[0].start)
    .map((c) => c.text).join("\n");

  /* declarations, everywhere */
  walk(ast, (node) => {
    if (node.type === "VariableDeclaration") {
      for (const declarator of node.declarations) {
        if (declarator.id.type !== "Identifier") {
          if (moduleNodes.has(node) || strictJs) {
            err(`js: ${fileLabel} destructures at module scope — declare one tokenised ` +
                `binding per line so the name is visible`);
          }
          continue;
        }
        const scope = moduleNodes.has(node) ? "module" : "function";
        const name = declarator.id.name;
        if (scope === "module") {
          checkDeclared(name, KEYWORD_DOMAIN[node.kind], node.kind, fileLabel, true);
        } else {
          checkLocal(name, KEYWORD_DOMAIN[node.kind], node.kind, fileLabel);
        }
        if (hasDataMarker(declarator, comments)) dataHolders.add(name);
        const literal = ownedObjectLiteral(declarator.init);
        if (literal) {
          ownObjects.add(name);
          if (!dataHolders.has(name) && !copyLiterals.has(literal)) {
            checkObjectMembers(literal, name, fileLabel, checkedLiterals);
          }
        }
      }
    } else if (node.type === "FunctionDeclaration" && node.id) {
      const scope = moduleNodes.has(node) ? "module" : "function";
      if (scope === "module") checkDeclared(node.id.name, "jsFUNC", "function", fileLabel, true);
      else checkLocal(node.id.name, "jsFUNC", "function", fileLabel);
    } else if (node.type === "ClassDeclaration" && node.id) {
      const scope = moduleNodes.has(node) ? "module" : "function";
      if (scope === "module") checkDeclared(node.id.name, "jsCLASS", "class", fileLabel, true);
      else checkLocal(node.id.name, "jsCLASS", "class", fileLabel);
      checkClassBody(node, fileLabel);
    }
  });

  function checkDeclared(name, expectedDomain, keyword, label, moduleScope) {
    if (!JS_TOKEN.test(name)) {
      err(`js: ${label} declares ${keyword} '${name}' — expected _${expectedDomain}_snake_name_ ` +
          `(module scope is tokenised)`);
      return;
    }
    const domain = domainOf(name);
    if (domain !== expectedDomain) {
      err(`js: ${label} declares '${name}' with ${keyword} but the domain says ${domain} — ` +
          `use _${expectedDomain}_…_`);
    }
    if (moduleScope) {
      if (!declaredByFile.has(name)) declaredByFile.set(name, []);
      declaredByFile.get(name).push(label);
      if (!stems.has(stemOf(name))) stems.set(stemOf(name), new Set());
      stems.get(stemOf(name)).add(domain);
      if (name === NAMESPACE && !namespaceFiles.includes(label)) namespaceFiles.push(label);
    }
  }

  function checkLocal(name, expectedDomain, keyword, labelName) {
    if (strictJs) {
      checkDeclared(name, expectedDomain, `${keyword} (function scope, --strict-js)`, labelName, false);
      return;
    }
    if (name.startsWith("_js") || name.startsWith("_css")) {
      err(`js: ${labelName} declares '${name}' in function scope — a token marks this file's ` +
          `vocabulary; locals carry no token, and shadowing one breaks the vocabulary`);
    }
  }

  function checkClassBody(classNode, label) {
    for (const member of classNode.body.body) {
      if (member.type === "MethodDefinition") {
        if (member.kind === "constructor") continue;
        const name = keyName(member.key);
        if (name === null) { warn(`js: ${label} has a computed class method — its name is ` +
                                   `built at runtime and cannot be tokenised`); continue; }
        expectDomain(name, "jsMETHOD", "method", label);
      } else if (member.type === "PropertyDefinition") {
        const name = keyName(member.key);
        if (name === null) { warn(`js: ${label} has a computed class field — cannot be tokenised`); continue; }
        expectDomain(name, "jsPROP", "class field", label);
      }
    }
  }

  function expectDomain(name, domain, kind, label) {
    const expected = domain === "jsMETHOD" ? "_jsMETHOD_" : "_jsPROP_";
    if (JS_TOKEN.test(name)) definedMembers.add(name);
    if (!JS_TOKEN.test(name)) {
      err(`js: ${label} defines ${kind} '${name}' — expected ${expected}snake_name_`);
      return;
    }
    const actual = domainOf(name);
    if (!(actual === "jsPROP" || actual === "jsMETHOD")) {
      err(`js: ${label} defines ${kind} '${name}' with the wrong domain — members are ` +
          `_jsPROP_ or _jsMETHOD_, not _${actual}_`);
    } else if (actual !== domain) {
      err(`js: ${label} defines ${kind} '${name}' — method shorthand is _jsMETHOD_, ` +
          `keys, fields and assignments are _jsPROP_`);
    }
  }

  function checkObjectMembers(literal, holder, label, seen) {
    if (seen.has(literal)) return;
    seen.add(literal);
    for (const property of literal.properties) {
      if (property.type === "SpreadElement") continue;
      if (property.shorthand) continue;                     // reuses an existing token
      const name = keyName(property.key);
      if (name === null) {
        warn(`js: ${label} has a computed key in an object bound to ${holder} — a built name ` +
             `cannot be tokenised or searched`);
        continue;
      }
      const isMethod = property.method || property.kind === "get" || property.kind === "set";
      expectDomain(name, isMethod ? "jsMETHOD" : "jsPROP", isMethod ? "method" : "property", label);
    }
  }

  /* every token reference, so a typo like _jsCONST_fetch_ for
     _jsPROP_fetch_ cannot pass as an unknown global */
  walk(ast, (node) => {
    let name = null;
    if (node.type === "Identifier") name = node.name;
    else if (node.type === "Literal" && typeof node.value === "string") name = node.value;
    if (!name || !JS_TOKEN.test(name)) return;
    if (!usedTokens.has(name)) usedTokens.set(name, new Set());
    usedTokens.get(name).add(fileLabel);
  });

  /* copy references: any _copy_ key read anywhere */
  walk(ast, (node) => {
    if (node.type !== "MemberExpression") return;
    const name = keyName(node.property);
    if (!name || !COPY_TOKEN.test(name)) return;
    if (!copyRefs.has(name)) copyRefs.set(name, []);
    copyRefs.get(name).push(fileLabel);
  });

  /* member access on objects this project defines */
  walk(ast, (node, parent) => {
    if (node.type !== "MemberExpression") return;
    const object = node.object;
    if (object.type !== "Identifier") return;
    if (!ownObjects.has(object.name) || dataHolders.has(object.name)) return;
    if (copyObjectNames.has(object.name)) return;      // copy keys are checked as copy
    const name = node.computed ? keyName(node.property) : keyName(node.property);
    if (name === null) { warn(`js: ${label(file)} indexes ${object.name} with a computed key — ` +
                               `cannot be checked`); return; }
    if (!(JS_TOKEN.test(name) && ["jsPROP", "jsMETHOD"].includes(domainOf(name)))) {
      err(`js: ${label(file)} accesses '${name}' on ${object.name}, an object this project ` +
          `defines — members are _jsPROP_snake_name_ or _jsMETHOD_snake_name_`);
    }
  });

  /* members added indirectly: Object.assign(target, {…}), Object.defineProperty */
  walk(ast, (node) => {
    if (node.type !== "CallExpression" || node.callee.type !== "MemberExpression") return;
    const origin = node.callee.object;
    if (origin.type !== "Identifier" || origin.name !== "Object") return;
    const method = keyName(node.callee.property);
    const receiver = node.arguments[0];
    const ours = receiver && receiver.type === "Identifier" &&
                 ownObjects.has(receiver.name) && !dataHolders.has(receiver.name);
    if (!ours) return;

    if (method === "assign" || method === "defineProperties") {
      for (const arg of node.arguments.slice(1)) {
        if (arg && arg.type === "ObjectExpression") {
          checkObjectMembers(arg, `${receiver.name} (Object.${method})`, fileLabel, checkedLiterals);
        }
      }
    } else if (method === "defineProperty") {
      const name = keyName(node.arguments[1]);
      if (name === null) {
        warn(`js: ${fileLabel} adds a computed property to ${receiver.name} via ` +
             `Object.defineProperty — a built name cannot be tokenised or searched`);
      } else {
        expectDomain(name, "jsPROP", "property (Object.defineProperty)", fileLabel);
      }
    }
  });

  /* this.<prop> inside a class */
  walk(ast, (node) => {
    if (node.type !== "MemberExpression") return;
    if (!node.object || node.object.type !== "ThisExpression") return;
    const name = keyName(node.property);
    if (name === null) return;
    if (!(JS_TOKEN.test(name) && ["jsPROP", "jsMETHOD"].includes(domainOf(name)))) {
      err(`js: ${fileLabel} uses 'this.${name}' — members are _jsPROP_snake_name_ or ` +
          `_jsMETHOD_snake_name_`);
    }
  });

  /* forbidden constructs */
  walk(ast, (node) => {
    if (node.type === "WithStatement") {
      err(`js: ${fileLabel} uses 'with' — banned (§6.2)`);
    }
    if (node.type === "CallExpression") {
      const callee = node.callee;
      if (callee.type === "Identifier" && callee.name === "eval") {
        err(`js: ${fileLabel} calls eval — banned (§6.2)`);
      }
      if (callee.type === "MemberExpression") {
        const method = keyName(callee.property);
        const target = callee.object.type === "Identifier" ? callee.object.name : "";
        if (target === "document" && (method === "write" || method === "writeln")) {
          err(`js: ${fileLabel} calls document.${method} — banned (§6.2)`);
        }
        if (SELECTOR_APIS.has(method)) checkSelectorCall(node, method, fileLabel);
        if (method === "setProperty") checkSetProperty(node, fileLabel);
      }
    }
    if (node.type === "NewExpression" && node.callee.type === "Identifier" &&
        node.callee.name === "Function") {
      err(`js: ${fileLabel} uses new Function — banned (§6.2)`);
    }
    if (node.type === "AssignmentExpression" && node.left.type === "MemberExpression") {
      const prop = keyName(node.left.property);
      if (["innerHTML", "outerHTML"].includes(prop)) {
        warn(`js: ${fileLabel} assigns to ${prop} — the convention requires textContent or a ` +
             `<template> clone (§6.2)`);
      }
      if (TEXT_PROPS.has(prop)) flagLiteralText(node.right, `${prop}`, fileLabel);
    }
    if (node.type === "CallExpression") {
      const method = node.callee.type === "MemberExpression" ? keyName(node.callee.property) : null;
      if (method === "setAttribute") {
        const attr = node.arguments[0];
        if (attr && attr.type === "Literal" && TEXT_ATTRS.has(attr.value)) {
          flagLiteralText(node.arguments[1], `setAttribute("${attr.value}", …)`, fileLabel);
        }
      }
      if (TEXT_CALLS.has(method)) flagLiteralText(node.arguments[1], method, fileLabel);
      if (node.callee.type === "Identifier" && DIALOG_CALLS.has(node.callee.name)) {
        flagLiteralText(node.arguments[0], node.callee.name + "()", fileLabel);
      }
    }
  });

  function flagLiteralText(value, sink, labelName) {
    if (!value) return;
    let text = null;
    if (value.type === "Literal" && typeof value.value === "string") text = value.value;
    if (value.type === "TemplateLiteral") {
      const words = value.quasis.filter((quasi) => HAS_LETTER.test(quasi.value.cooked || ""));
      if (words.length) text = value.quasis.map((quasi) => quasi.value.cooked).join("");
    }
    if (text === null || !HAS_LETTER.test(text)) return;
    err(`js: ${labelName} writes the literal ${JSON.stringify(text)} into ${sink} — user-facing, ` +
        `language-dependent text comes from the copy section: declare _copy_snake_name_ there ` +
        `and read it here`);
  }

  function checkSelectorCall(node, method, labelName) {
    const arg = node.arguments[0];
    if (!arg || arg.type !== "Literal" || typeof arg.value !== "string") return;
    const selector = arg.value;
    const tokens = selector.match(/_css(?:CLASS|ID)_[A-Za-z0-9_]*_/g) || [];
    if (method === "getElementById") {
      if (!tokens.length) {
        err(`js: ${labelName} getElementById('${selector}') — pass a _cssID_ token`);
        return;
      }
      for (const token of tokens) {
        if (!CSS_TOKEN.test(token) || domainOf(token) !== "cssID") {
          err(`js: ${labelName} getElementById('${selector}') — expected a _cssID_snake_name_ token`);
        } else if (!markupIds.has(token)) {
          err(`js: ${labelName} getElementById('${token}') — no element in the markup has that id`);
        }
      }
      return;
    }
    if (!tokens.length) {
      err(`js: ${labelName} ${method}('${selector}') — selectors are _cssCLASS_ or _cssID_ tokens, ` +
          `never vendor or bare class names`);
      return;
    }
    for (const token of tokens) {
      if (!CSS_TOKEN.test(token)) {
        err(`js: ${labelName} ${method}('${selector}') — '${token}' is not a token`);
      } else if (domainOf(token) === "cssID" && !markupIds.has(token)) {
        err(`js: ${labelName} ${method}('${token}') — no element in the markup has that id`);
      } else if (domainOf(token) === "cssCLASS" && !markupTokens.has(token)) {
        err(`js: ${labelName} ${method}('${token}') — no element in the markup carries that class ` +
            `(markup created at runtime belongs in a <template>)`);
      } else if (domainOf(token) === "cssVAR") {
        err(`js: ${labelName} ${method}('${token}') — a custom property is not a selector`);
      }
    }
  }

  function checkSetProperty(node, labelName) {
    const arg = node.arguments[0];
    if (!arg || arg.type !== "Literal" || typeof arg.value !== "string") {
      err(`js: ${labelName} style.setProperty() needs a literal custom property name`);
      return;
    }
    const name = arg.value;
    if (!CSS_VAR.test(name)) {
      err(`js: ${labelName} style.setProperty('${name}') — expected --_cssVAR_snake_name_`);
      return;
    }
    const token = name.slice(2);
    if (!declaredCssVars.has(token)) {
      err(`js: ${labelName} sets ${name}, which no stylesheet declares — declare it in :root`);
    }
  }

  /* class members created via classList calls on any receiver */
  walk(ast, (node) => {
    if (node.type !== "CallExpression" || node.callee.type !== "MemberExpression") return;
    const method = keyName(node.callee.property);
    if (!["add", "remove", "toggle", "replace"].includes(method)) return;
    const receiver = node.callee.object;
    const onClassList = receiver.type === "MemberExpression" && keyName(receiver.property) === "classList";
    if (!onClassList) return;
    for (const arg of node.arguments) {
      if (arg.type !== "Literal" || typeof arg.value !== "string") continue;
      const value = arg.value;
      if (isVendor(value, vendorClasses)) continue;
      if (!CSS_TOKEN.test(value) || domainOf(value) !== "cssCLASS") {
        err(`js: ${fileLabel} classList.${method}('${value}') — class names are _cssCLASS_ tokens ` +
            `(or declared vendor classes)`);
      }
    }
  });

  /* any string that looks like a token must be one */
  walk(ast, (node) => {
    if (node.type !== "Literal" || typeof node.value !== "string") return;
    const value = node.value;
    if (STORE_KEY.test(value)) return;
    for (const token of value.match(TOKENISH) || []) {
      if (JS_TOKEN.test(token) || CSS_TOKEN.test(token) || COPY_TOKEN.test(token)) continue;
      err(`js: ${fileLabel} string '${value}' contains '${token}', which is not a valid token ` +
          `— names are snake_case with no doubled underscores`);
    }
  });

  /* member definitions count as names this file brings into existence */
  walk(ast, (node) => {
    if (node.type !== "AssignmentExpression" || node.left.type !== "MemberExpression") return;
    const receiver = node.left.object;
    if (receiver.type !== "Identifier" || !ownObjects.has(receiver.name)) return;
    const name = keyName(node.left.property);
    if (name && JS_TOKEN.test(name)) definedMembers.add(name);
  });

  /* FILE INDEX (files only: a block inside index.html has no header of its own) */
  for (const name of definedMembers) {
    if (!declaredTokens.has(name)) declaredTokens.set(name, fileLabel);
  }
  const declaredHere = [
    ...[...declaredByFile.entries()]
      .filter(([, owners]) => owners.includes(fileLabel)).map(([name]) => name),
    ...definedMembers,
  ];
  for (const name of declaredHere) {
    if (!declaredTokens.has(name)) declaredTokens.set(name, fileLabel);
  }

  /* an inline block is part of index.html, which has no FILE INDEX of its own */
  if (!file.inline) {
    for (const name of declaredHere) {
      if (!header.includes(name)) {
        err(`header: ${fileLabel} declares ${name} but does not list it in its FILE INDEX`);
      }
    }
    for (const match of header.match(/_js[A-Za-z0-9_]*_/g) || []) {
      if (JS_TOKEN.test(match) && !declaredHere.includes(match)) {
        warn(`header: ${fileLabel} lists ${match}, which it does not declare here`);
      }
    }
  }
}

/* ── project-wide ─────────────────────────────────────────────────────── */

for (const [name, owners] of declaredByFile) {
  const unique = [...new Set(owners)];
  if (unique.length > 1) {
    err(`js: ${name} is declared in ${unique.length} files (${unique.join(", ")}) — ` +
        `a token has exactly one definition project-wide`);
  }
}
for (const [token, where] of usedTokens) {
  if (declaredTokens.has(token)) continue;
  const who = [...where].join(", ");
  err(`js: ${who} mentions ${token}, which nothing declares — a token that resolves ` +
      `to nothing is a typo, and the module system will not tell you`);
}

for (const [key, readers] of copyRefs) {
  if (!copyKeys.has(key)) {
    const who = [...new Set(readers)].join(", ");
    err(`js: ${who} reads ${key}, which no copy section defines`);
  }
}
for (const [key, site] of copyKeys) {
  if (!copyRefs.has(key)) {
    warn(`copy: ${key} in ${site.file} is never read — delete it or use it`);
  }
}

for (const [stem, domains] of stems) {
  if (domains.size > 1) {
    warn(`js: stem '${stem}' is declared as ${[...domains].sort().join(", ")} — one stem, ` +
         `one meaning; give the value and the function different stems`);
  }
}

function label(file) {
  return file ? file.name : "script";
}

process.stdout.write(JSON.stringify({ errors, warnings, namespaceFiles }));
