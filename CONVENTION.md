# Code Convention

**Version:** 3.0 · **Status:** binding · **Applies to:** every browser project in this repository

> Every project has exactly one entry point, `index.html`. Everything else that ships with it is your call.
> Every name you invent — in markup, in stylesheets, in scripts — carries a token that says what kind of name it is.

---

## 0. Quick reference

| # | Rule |
|---|------|
| 001 | A project folder has **exactly one HTML file, `index.html`** — the entry point. Any number of `.css`, `.js` and asset files may accompany it. |
| 002 | `index.html` loads every companion itself. **No orphan files**, no build step, no packages. Third-party CSS, JS and fonts may be loaded from a CDN (§9.1) — that is allowed, not banned. |
| 003 | CSS lives in `<style>` blocks and/or `.css` files; JS in `<script>` blocks and/or `.js` files. Any number of either, mixed freely, inline and linked alike (§2). Behaviour never lives in markup attributes. |
| 004 | Every CSS class or id you define carries a token: `_cssCLASS_name_` / `_cssID_name_`. |
| 005 | Every name you define in JS — binding, function, class, **method, property** — carries a token naming what it declares: `_jsCONST_`, `_jsVAR_`, `_jsFUNC_`, `_jsMETHOD_`, `_jsPROP_`, `_jsCLASS_`. |
| 006 | Grammar: `_<domain>_<name>_` — styling domains `cssCLASS`, `cssID`, `cssVAR`; declaration domains `jsCONST`, `jsVAR`, `jsFUNC`, `jsMETHOD`, `jsPROP`, `jsCLASS`. |
| 007 | Every name is **snake_case**, in every domain — `_cssCLASS_btn_primary_`, `_jsCONST_btn_primary_`. One stem is spelled one way everywhere. |
| 008 | Tokens are **project-global**: defined once, referenced from any file. A JS token is declared in exactly one file, project-wide. |
| 009 | Every `.css` / `.js` file opens with a **FILE INDEX** header listing the names it declares. |
| 010 | No inline `style=`, no `on*=`, no runtime-built token strings, no generated/minified files. |
| 011 | Third-party assets load over **https**, pinned to a version. Their class names are **vendor classes** — declared once in `index.html`, never tokenised, and never confused with names you own (§9.1). |
| 012 | To guarantee availability, vendor the artifact into a **declared vendor path** (`vendor/`). Those files are exempt from every naming rule, listed with a sha256 in `vendor/VENDORS.md`, and an edited vendored file fails the linter (§9.2). |
| 013 | User-facing, language-dependent text that a **script** renders is never inline: it comes from the file's **copy section** — an object of `_copy_snake_name_` entries declared first in that file (§8.1). |

---

## 1. Scope

A **project** is a folder with one `index.html` at its root, plus whatever files that page needs. The convention governs **the names you write inside those files** and the links between them. It deliberately does not govern:

- **file names** — call them what you like; the convention applies to the code inside them, not to the filenames;
- **how many files you use**, how you split them, or which folder they sit in;
- **asset files** — images, fonts, data files may sit next to the page.

Three things are explicitly **permitted** and must not be read as violations:

- **CDN dependencies** — Google Fonts, a CSS framework, a JS library from jsDelivr or unpkg, an icon font. Loading them is normal use of the platform, not a breach of this convention. §9.1 states the conditions.
- **Vendored artifacts** — copying a framework or font into the project so it survives an outage is encouraged, not a workaround. §9.2 defines the folder and the manifest.
- **Files of any name, count and layout** — see §2.
- **Code you did not write** — framework classes, library methods and browser APIs are their own vocabulary; you neither tokenise them nor rename them.

What is *not* permitted is a project that depends on **its own** backend to work: if the page needs a server you wrote, it belongs in another repository. A third-party CDN is not that.

What it does govern is the thing a single-file page cannot enforce and a multi-file page needs most: **an interlinked project must not develop two vocabularies.** One stylesheet's `_cssCLASS_button_` and another's `_cssCLASS_btn_` for the same widget is the failure this document exists to prevent. Hence rule 008: a token means one thing across the entire project, and a JS name is declared exactly once, project-wide.

Two pressures shape the JS rules. First, **kind**: the domain states what kind of binding a name is, because that is what a reader needs before anything else — a `_jsFUNC_` can be called, a `_jsCONST_` is a value, a `_jsVAR_` will change. Second, **collision**: classic scripts (`<script src>`, no modules) share one global scope, and because every file wraps its internals in an IIFE (§6.2) the only name that actually reaches that scope is the shared namespace — the one place where a duplicate really does overwrite silently. For everything else the collision is at the level of *reading*: the same stem declared in two files means a search for that token returns two definitions, and no human can tell which one a third file meant. So uniqueness is a source-level rule, not a runtime one, and it is why a stem has one meaning project-wide.

Nothing in a token claims where a name lives — that is the header's job (§3) and the uniqueness rule's guarantee.

---

## 2. Project layout

```
projects/counter/
├── index.html          ← the only HTML file, and the only entry point
├── counter.css         ← loaded by index.html
├── store.js            ← loaded by index.html
└── counter.js          ← loaded by index.html
```

Assets — images, fonts, data files — carry no naming rule at all: name them
what the tool that made them suggests, put them where they belong.

```
projects/ledger/
├── index.html                          147  page, inline tokens, inline bootstrap, CDN + vendor links
├── styles/base.css                      51  document defaults, the two font stacks
├── styles/ledger.css                   338  layout and every component
├── vendor/VENDORS.md                     9  package, version, source, sha256
├── vendor/modern-normalize.min.css       9  third-party bytes, exempt from every naming rule
├── core.js                              75  namespace toolbox: locale, text, money, date, uid, storage
├── expense.js                           46  _jsCLASS_expense_ — one record and its views
├── ledger.js                            51  _jsCLASS_ledger_ — add, remove, find, total, ratio
├── view.js                             149  rendering: rows from a <template>, summary, dialog
└── app.js                              229  bootstrap: migrate, wire, translate, boot
```

**The hard rules:**

1. Exactly **one** `.html` file per project folder, named `index.html`. A second HTML file is a second project: give it its own folder.
2. Every `.css` and `.js` in the project is **loaded by `index.html`** (`<link rel="stylesheet" href>` / `<script src>`). A stylesheet nobody links, or a script nobody loads, is dead weight and a review failure — it is the one file-related rule, and it exists to catch orphans, not to limit you.
3. Every referenced file must exist. A `404` in development is a build error we don't get to have.
4. Nested folders may hold their own `index.html`; that subtree is then a **separate project** and is linted as one.
5. No generated or minified files (`.min.js`, `.map`) for code you author. The single exception is a **declared vendor path**, where artifacts ship exactly as published (§9.2).

**Inline blocks are equal citizens.** Any number of `<style>` and `<script>` blocks may sit in `index.html` alongside any number of linked `.css`/`.js` files. Neither form is required and there is no preferred ratio: a single self-contained `index.html` and a page with ten linked files are equally compliant. Two consequences worth knowing:

- An inline block has **no FILE INDEX of its own** — the page is the context (§3). Every other rule applies to it unchanged: tokens, the copy section (§8.1), member rules, `/* data */`, the JS bans.
- Inline blocks **count in load order at the position they appear**, so a `<script>` block declaring the shared namespace must still be the first script on the page (§6.2).

---

## 3. File headers

Every `.css` and `.js` **file** begins with a file index: what this file is for, and the names it **declares**. An inline `<style>` or `<script>` block inside `index.html` needs no header — it is part of the page, and the page is the header. Declared means *brought into existence here*:

- in JS — `const` / `let` / `var` / `function` / `class` at module scope;
- in CSS — the `--_cssVAR_*` custom properties this file owns.

Referencing a token another file declared needs no entry. Only definitions do.

```js
/* FILE INDEX — store.js
   ROLE      persistence helpers, exposed through the shared namespace
   DECLARES  _jsVAR_app_          the one global this project creates
             _jsFUNC_load_json_()  read a JSON value with a fallback
             _jsFUNC_save_json_()  write a JSON value, ignoring quota errors
*/
```

```css
/* FILE INDEX — counter.css
   ROLE      all styling for the counter
   DECLARES  --_cssVAR_ink_  --_cssVAR_paper_  --_cssVAR_line_  --_cssVAR_accent_
             --_cssVAR_space_sm_  --_cssVAR_space_md_  --_cssVAR_space_lg_  --_cssVAR_radius_
*/
```

The header is not ceremony: it is the only place a reviewer can see a file's public surface without reading it, and the linter holds you to it in both directions — every declared name must be listed, and nothing else should be.

---

## 4. The naming grammar

```
token      ::= "_" domain "_" name "_"
domain     ::= css-domain | js-domain | text-domain
css-domain ::= "cssCLASS" | "cssID" | "cssVAR"
js-domain  ::= "jsCONST" | "jsVAR" | "jsFUNC" | "jsMETHOD" | "jsPROP" | "jsCLASS"
text-domain ::= "copy"
name       ::= segment ( "_" segment )*
segment    ::= [a-z0-9]+
```

```regex
^_(?:cssCLASS|cssID|cssVAR)_[a-z0-9]+(?:_[a-z0-9]+)*_$                          # styling
^_(?:jsCONST|jsVAR|jsFUNC|jsMETHOD|jsPROP|jsCLASS)_[a-z0-9]+(?:_[a-z0-9]+)*_$   # declarations
^_copy_[a-z0-9]+(?:_[a-z0-9]+)*_$                                              # UI text
```

### 4.1 The ten domains

Every domain names the **thing being defined**. That is the whole point of the token: it tells you the kind of name before you read anything else, so you never have to infer "is `cta` a class or an id or a function" from context.

| Token | Marks | Appears in |
|---|---|---|
| `_cssCLASS_name_` | a **CSS class you define** | `class=` attributes, CSS selectors |
| `_cssID_name_` | a **CSS/HTML id you define** | `id=`, CSS selectors, `for=`, `href="#…"`, `aria-*` |
| `_cssVAR_name_` | a **CSS custom property you define**, written `--_cssVAR_name_` | CSS only |
| `_jsCONST_name_` | a **`const` binding** | JS only |
| `_jsVAR_name_` | a **`let` or `var` binding** — something reassigned | JS only |
| `_jsFUNC_name_` | a **`function` declaration** | JS only |
| `_jsMETHOD_name_` | a **method** — shorthand in a class body or object literal, including `get` / `set` / `async` / `static` | JS only |
| `_jsPROP_name_` | a **property** — an object-literal key, a class field, or an assignment onto an object you define | JS only |
| `_jsCLASS_name_` | a **`class` declaration** | JS only |
| `_copy_name_` | a **translatable UI string** — a key in a file's copy section (§8.1) | JS only |

The JS domains group by binding kind rather than by keyword: `let` and `var` both mean "this binding changes", and the difference between them is an implementation detail, not something a reader of a name needs. `const`, `function` and `class` are distinct because they behave distinctly — a constant is a value, a function is callable, a class is constructible — and the token should not make you open the file to find out which. `_jsMETHOD_` and `_jsPROP_` extend the same logic to members: everything hanging off an object or class you define is a name you invented, so it is named by the same grammar as the object itself.

**The one exemption: data.** A value that is *stored* rather than *called* — the state shape written to `localStorage`, the fallback passed to a loader, an inline JSON seed — carries plain keys, because its keys describe a payload, not an API, and stamping tokens into persisted data would have to be migrated forever. Such values are marked explicitly with `/* data */` immediately after the `=` (or before the literal). Everything without that marker is API surface and is tokenised. The marker is not a loophole; it is a claim a reviewer can check against the code.

Note what the token deliberately does **not** say: where the name lives. `_jsFUNC_validate_` in one file may be private to that file while `_jsFUNC_validate_` in another is shared through the namespace. Scope is stated in the FILE INDEX header (§3) and guaranteed collision-free by the uniqueness rule (§8). Encoding scope in the name was considered and rejected: it doubles the token length to duplicate information the header already carries, and it makes renaming a name's visibility a rename of the name itself.

### 4.2 One name grammar: snake_case everywhere

Every name, in every domain, is snake_case. The trade this makes is deliberate:

```js
const _jsCONST_btn_primary_ = document.querySelector("._cssCLASS_btn_primary_");
//    └── stem: btn_primary                └── stem: btn_primary — the same string
```

1. **One stem, one spelling.** A rename touches one string, not a translation between two conventions. The linter still checks that the CSS token a script queries exists in the markup, so a rename cannot rot a file you didn't open.
2. **`_` is already the delimiter.** A name adds no second separator to remember: the token's shape is always `_domain_name_`, and the domain is the only uppercase run in it, so `_cssCLASS_` and `_jsPROP_` stay visible as the leading marker.
3. **A hyphen can never appear in a token.** Your names therefore cannot be confused with framework classes (`btn-primary`), CSS keywords (`flex-end`), or anything that spells its own words with hyphens — the separator itself tells you whose name it is.
4. **Hygiene the grammar enforces.** Exactly one leading and one trailing underscore; no empty segments, so `__` is invalid; digits are allowed inside a segment (`space_2xl` reads better than `space2xl`, both are legal).

The cost, stated plainly: `_cssCLASS_btn_primary_` has five underscores and can read as a run of separators until your eye learns to find the domain. That is the price of not maintaining two spellings of every stem, and it is why the domain is uppercase — it is the one landmark in the token worth training your eye on.

### 4.3 Naming the `name` part

- Lowercase only: `user-card`, not `userCard`; `_jsCONST_user_card_`, not `_jsCONST_userCard_`.
- 2–32 characters.
- Name the **thing**, not the appearance: `_cssCLASS_alert_banner_`, not `_cssCLASS_red_box_`.
- Variants extend the base stem: `_cssCLASS_btn_`, `_cssCLASS_btn_primary_`, `_cssCLASS_btn_danger_`.
- States use a reserved `is_` / `has_` prefix on the component's stem: `_cssCLASS_is_open_`, `_cssCLASS_has_error_`, `_cssCLASS_card_is_selected_`.
- Functions are verbs: `_jsFUNC_load_json_`, `_jsFUNC_render_total_`; booleans start `is_` / `has_`.
- The token outranks habit: write `const _jsCONST_max_step_ = 10;`, not `MAX_STEP`.
- **One stem, one meaning.** `_jsFUNC_total_` and `_jsCONST_total_` are different identifiers but the same word; they will be read as the same concept. Use distinct stems — and prefer a member over a duplicate binding: if a function is reached as `_jsVAR_app_._jsPROP_load_json_`, do not also declare `_jsFUNC_load_json_`.
- **Members follow their syntax.** Method shorthand (`name() {}`, `get name() {}`) is `_jsMETHOD_`. A key written with a colon, a class field, or an assignment onto an object you define (`obj.name = …`, `this.name = …`) is `_jsPROP_`, even when the value is a function.
- A value that is never reassigned is `_jsCONST_` even when it holds an object or array. Mutating an object's properties is not reassigning the binding.
- Nothing may be named only after its type or an HTML element (`div`, `button`, `data`, `value`).

### 4.4 Composition rules

- Maximum **4** tokens per `class` attribute; a fifth means extract a component.
- An `id` attribute holds exactly one `_cssID_` token.
- **One meaning, whole project.** A token used by two files must mean the same widget or value in both. Two different things never share a token, and one thing never gets two tokens.
- **No runtime-built names.** No string concatenation that assembles a token (`"_cssCLASS_" + kind`), no computed custom property names. Toggle a fixed state token instead: `node.classList.toggle("_cssCLASS_is_open_")`. Assembled names are unsearchable, which defeats the convention.
- The same stem may appear as a CSS token and a JS token when a script works with that element — that pairing is the intended linkage, and the only way the two vocabularies touch.

### 4.5 Examples

| ✅ Correct | ✗ Wrong | Why |
|---|---|---|
| `_cssCLASS_nav_item_` | `nav-item` | bare class |
| `_cssID_main_canvas_` | `#mainCanvas` | camelCase, no token |
| `_cssVAR_space_md_` | `--spaceMd` | camelCase |
| `_cssCLASS_btn_primary_` | `_cssCLASS_btn-primary_` | one grammar: no hyphens in a name |
| `_jsCONST_btn_primary_` | `_jsCONST_btn-primary_` | JS: hyphens are a syntax error |
| `const _jsCONST_total_ = 0` | `const total = 0` | untokenised module-scope name |
| `_jsFUNC_render_()` | `_jsFUNC_Render_()` | no capitals |
| `_jsMETHOD_tick_() {}` | `tick() {}` | untokenised method |
| `{ _jsPROP_min_: 1 }` | `{ min: 1 }` | untokenised object key |
| `{ v: 1 }` | `{ _jsPROP_v_: 1 }` | data keys stay plain — mark the value `/* data */` |
| `_jsVAR_app_._jsPROP_save_()` | `_jsVAR_app_.save()` | untokenised member access |
| `_cssCLASS_is_open_` | `_cssCLASS_open_` | states use `is_`/`has_` |
| `class="btn btn-primary _cssCLASS_btn_bulk_"` | `class="btn-primary btnPrimary"` | vendor classes keep their own hyphens; yours never have any |

---

## 5. CSS rules

1. **Every class and id selector is a token.** Element selectors (`button`, `h1`), attribute selectors on real attributes (`[aria-expanded="true"]`), pseudo-classes, pseudo-elements and `@media`/`@supports` are unrestricted.
2. **One home per component.** A widget's rules live in one stylesheet. Splitting `_cssCLASS_card_` across three files makes cascade order load-bearing, which is how multi-file CSS rots.
3. **One home per custom property.** Every `--_cssVAR_*` is declared exactly once, project-wide. Two files declaring the same variable means one of them is silently losing.
4. **`:root` holds the literals.** Colours, spacing, radii and durations are declared as `--_cssVAR_*` in a `:root` block and referenced elsewhere. A hex code inside a component rule is a review failure.
5. **Specificity ceiling:** at most one id **or** two classes per complex selector; no descendant chains deeper than three.
6. **No `!important`** except in a documented `@layer utilities` block.
7. **No attribute-substring selectors** (`[class*="…"]`, `[class^="…"]`).
8. **No inline `style=`** attributes. Dynamic values travel through custom properties set from JS — `node.style.setProperty("--_cssVAR_progress_", pct)` — which is the only sanctioned JS→CSS channel.
9. **State is a token**, not an inline style: `_cssCLASS_is_open_`, `_cssCLASS_has_error_`.
10. Project stylesheets are linked from `index.html`, never `@import`ed, so load order is visible in one place. `@import` of a **CDN** stylesheet is allowed (§9.1); `@import` of a local file is not.
11. Always style `:focus-visible` for interactive elements; never `outline: none` without a replacement.

```css
:root {
  --_cssVAR_ink_: #14161a;
  --_cssVAR-paper_: #f7f8fa;   /* ✗ hyphen inside the token body */
  --_cssVAR_paper_: #f7f8fa;   /* ✓ */
  --_cssVAR_space_md_: 1rem;
}

._cssCLASS_card_ { padding: var(--_cssVAR_space_md_); }
._cssCLASS_card_is_selected_ { outline: 2px solid var(--_cssVAR_ink_); }
._cssCLASS_btn_:hover { border-color: var(--_cssVAR_ink_); }
```

---

## 6. JavaScript rules

### 6.1 Which names get a token

| Scope | Rule |
|---|---|
| **Module scope** — `const`, `let`, `var`, `function`, `class` at the top level of a file or of its IIFE | **MUST** carry a token whose domain matches what it declares (`_jsCONST_` / `_jsVAR_` / `_jsFUNC_` / `_jsCLASS_`), and **MUST** be declared in exactly one file project-wide (rule 008). |
| **Function scope** — locals and parameters | **Exempt.** Plain names, unsigned (`const total = …`, `(direction) => …`); `camelCase` is the natural choice since they carry no token. |

| You write | The token is |
|---|---|
| `const x = …` | `_jsCONST_x_` |
| `let x = …` / `var x = …` | `_jsVAR_x_` |
| `function x() {…}` | `_jsFUNC_x_` |
| `class x {…}` | `_jsCLASS_x_` |
| `x() {…}` inside a class or object literal | `_jsMETHOD_x_` |
| `x: …` in an object literal you define, or a class field `x = …` | `_jsPROP_x_` |
| `obj.x = …` / `this.x = …` on an object you define | `_jsPROP_x_` |
| any of the above with `/* data */` after the `=` | exempt — stored data, not API |

The linter reads the keyword and enforces the match, so a constant can't drift into `_jsVAR_` because it was reassigned once and then wasn't.

A token means *"this name is part of this file's public vocabulary"*; a local is not. Tokenising locals triples the noise without adding traceability, while tokenising module scope guarantees that no name in the project can collide with a browser global (`name`, `status`, `length`, `top`, `origin` are all live `window` properties). `--strict-js` extends the rule to locals if a project wants it.

### 6.2 Structure, per file

1. **One IIFE per file**, `"use strict";` first. A file's internals stay internal — nothing inside reaches the shared global scope, which is what keeps rule 008 a rule about meaning rather than about runtime crashes.
2. **One shared namespace for cross-file state.** Classic scripts can only talk through globals, so the project declares exactly one:

   ```js
   var _jsVAR_app_ = {};
   ```

   Declared once, in the **first** script `index.html` loads — counting inline blocks at the position they appear, not just linked files. Every other script reads and writes it, and its members are tokenised like any other property: `_jsVAR_app_._jsPROP_load_json_(…)`. (`var` because the binding is deliberately a global; the domain is chosen by the keyword, as always.)
3. **Query once, at startup.** Resolve elements into tokenised module-scope `const`s:
   ```js
   const _jsCONST_btn_inc_ = document.querySelector("._cssCLASS_btn_inc_");
   ```
   Selector strings are literals, never assembled, so they stay greppable and typo-checkable.
4. **No inline handlers.** `addEventListener` only; prefer one delegated listener on a stable root for repeated elements.
5. **One state object, one render.** State is the single source of truth; `render()` maps state to DOM; handlers mutate state, then render. Handlers touch the DOM only to read event targets.
6. **No HTML injection.** Never put interpolated user input in `innerHTML`; use `textContent` or `<template>` + `cloneNode(true)`.
7. **No `eval`, `new Function`, `document.write`, or synchronous XHR.**
8. **No destructuring at module scope** — `const { a, b } = …` hides names from the token check. One tokenised binding per line.
9. **Order inside a file:** constants → state → DOM references → persistence → pure helpers → render → wiring → init.
10. **No module system.** No `type="module"`, no `import`/`export`, no bundler. Files are classic scripts, ordered by `index.html`.

### 6.3 Methods and properties

Everything you hang off an object or a class is a name you invented, so it carries a token. The rule follows the **syntax**, not the value:

| You write | Token |
|---|---|
| `name() {…}` in a class body or object literal | `_jsMETHOD_name_` |
| `get name() {…}` / `set name(…)` / `async name()` / `static name()` | `_jsMETHOD_name_` |
| `name: value` in an object literal you define | `_jsPROP_name_` |
| `name = value` as a class field | `_jsPROP_name_` |
| `obj.name = value`, `obj` being an object you define | `_jsPROP_name_` |
| `this.name = value` inside a class | `_jsPROP_name_` |

```js
const _jsCONST_limits_ = {
  _jsPROP_min_: 1,
  _jsPROP_max_: 10,
  _jsMETHOD_clamp_(value) {
    return Math.min(this._jsPROP_max_, Math.max(this._jsPROP_min_, value));
  }
};

class _jsCLASS_timer_ {
  _jsPROP_ticks_ = 0;
  _jsMETHOD_tick_() { this._jsPROP_ticks_ += 1; }
  get _jsMETHOD_is_running_() { return this._jsPROP_ticks_ > 0; }
}
```

Boundaries — what is not yours to name, and is therefore exempt:

- **Members of APIs you did not define**: `node.textContent`, `localStorage.getItem`, `Math.max`. Naming those is the platform's job.
- **Stored data** marked `/* data */` (§4.1): the state shape, a JSON seed, a deserialized payload. Its keys and any later `obj.key = …` writes are exempt.
- **Shorthand properties** (`{ _jsCONST_x_ }`) reuse an existing tokenised name, so they add no second token.
- **`constructor`** is named by the language; it is exempt by definition.

The linter checks object literals bound to a tokenised name, class bodies, member access on objects the project itself declares, and `this.…` assignments inside classes. It cannot see an object you build dynamically and pass around, which is why the review checklist still asks about meaning.

---

## 7. HTML rules

- `<html lang>` set; one `<main>`, one `<h1>`, headings in order.
- Semantic elements first (`button`, `label`, `nav`, `dialog`), `div` last.
- Any element a script queries carries the CSS token that script selects on, **in the markup**. If a script creates elements dynamically, its markup lives in a `<template>` in `index.html`, so the token is still greppable and lintable.
- Ids are `_cssID_` tokens even when only JS reads them: a token names the element, not its consumer.
- ARIA state mirrors state tokens: `_cssCLASS_is_open_` on the element means `aria-expanded="true"` on it, both set in `render()`.
- `data-*` may carry inert data read by render (`data-index`); it never carries behaviour. Behaviours hang off tokens.
- Section banner comments only; no commented-out code.
- All interactive behaviour comes from scripts; no `onclick`, no `javascript:` URLs.

---

## 8. Data, persistence, configuration

- **Storage keys** use the store prefix: `_store_<project-slug>_<key>_`, e.g. `_store_counter_state_`. The slug in the key means two projects can never collide in `localStorage`.
- Keys live in `_jsCONST_` constants, never inlined at call sites.
- Persisted payloads are versioned (`v: 1`) and read through one guarded accessor that catches parse errors and falls back to defaults. A version bump ships a migration, not a silent reset.
- **Inline seed data** lives in one block, read through a tokenised constant:

  ```html
  <script type="application/json" id="_cssID_app_data_">
    { "v": 1, "items": [] }
  </script>
  ```

- **Third-party resources come from CDNs; your own backend does not exist here.** Fonts, frameworks and libraries loaded over https are fine (§9.1). What stays out of scope is a page that calls an API *you* operate — that needs a server, and a server needs a repository (§1). Bundling a CDN file into the project instead of linking it is also fine, and is the way to make a project work offline.
- Other configuration constants sit at the top of a script as tokenised `const`s with a one-line comment each.

### 8.1 User-facing text: the copy section

Text the user reads, that the *script* produces, and that would change with the interface language, is never written inline. It lives in one **copy section** per file that renders it — an object of `_copy_` entries, declared before anything else in that file.

```js
(() => {
  /* ── copy: the only place this file spells words the user reads ────── */
  const _jsCONST_counter_copy_ = {
    _copy_note_none_: "No clicks yet",
    _copy_note_one_: "1 click",
    _copy_note_many_: "clicks",
  };

  const _jsCONST_store_key_ = "_store_counter_state_";
  // …everything else
})();
```

1. **Sinks.** Anything the user reads that a script writes: `textContent`, `innerText`, `outerText`, `innerHTML`, `title`, `placeholder`, `alt`, `aria-label` / `aria-description` / `aria-placeholder` via `setAttribute`, `alert` / `confirm` / `prompt`, `insertAdjacentText` / `insertAdjacentHTML`. A string literal containing letters in any of these is an error. A number, a variable, or a copy entry is fine.
2. **One section per file, declared first.** Its name contains `copy` (`_jsCONST_counter_copy_`, `_jsCONST_editor_copy_`). A second section in the same file is an error: text is a definition, and definitions go at the top, not next to the code that happens to use them.
3. **Keys are `_copy_snake_name_` tokens**, project-global like every other token: one entry per name across the whole project, every reference resolves, unused entries are reported.
4. **Values are strings**, or a locale map when the project ships more than one language:

   ```js
   _copy_note_one_: { en: "1 click", es: "1 clic" },
   ```

   Every entry in a section must carry the same set of locales, so a missing translation is a build error rather than a silent fallback.
5. **Composition, not assembly.** `${count} ${_jsCONST_counter_copy_._copy_note_many_}` is allowed — a number plus a copy entry. `count + " clicks"` is not: the word belongs in the dictionary. Plurals are separate entries selected in code (`_one_`, `_many_`), never a suffix attached at runtime, because languages disagree about where the plural boundary sits.
6. **Static markup keeps its literal text.** This rule targets what the script renders. Markup text is the no-JS fallback and already the definition for its language.

Why bother: every translatable string becomes greppable (`_copy_` finds them all), reviewable in one block per file, countable before a translation job, and impossible to hide inside a render function as a hardcoded English sentence.

What this does **not** cover is recorded in §12.3 — chiefly text assembled in a helper and returned, which passes through the sink check as an ordinary variable.

---

## 9. Assets and typography

- Icons and illustrations: inline `<svg>`, `currentColor` for tint, tokens on the parts you style. Asset files are permitted when an image is genuinely an asset, not a diagram.
- Fonts: the system stack — `font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` — is the default and always the fallback. A webfont from a CDN or a bundled `.woff2` is allowed; it goes **first** in the stack and the system stack stays behind it.
- Animation honours `prefers-reduced-motion: reduce`.
- Asset file names are unconstrained (§1); the tokens inside the files that use them are not.

### 9.1 Third-party resources (CDNs)

CDNs are permitted. This section exists because a convention full of rules about naming and self-containment reads like a ban if it never says otherwise.

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet"
      href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap">
<link rel="stylesheet"
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"
      crossorigin="anonymous">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"
        integrity="sha256-…" crossorigin="anonymous"></script>
```

The rules that apply:

1. **https only.** An `http://` reference fails the linter — mixed content is blocked by browsers anyway.
2. **Pin the version** (`bootstrap@5.3.3`, not `bootstrap@latest`; font families pinned by weight list). A floating version means the page changes without a commit.
3. **Carry `integrity` when the CDN publishes it.** Missing SRI is a warning, not an error.
4. **Declare what you did not write.** Every class name a framework puts in your markup is a *vendor class*: it is not yours to name, so it carries no token. Declare them once in `index.html`:

   ```html
   <!-- VENDOR CLASSES (bootstrap 5.3.3): btn, btn-*, container, row, col-*, form-control, mb-* -->
   ```

   Entries are class names, or a stem ending in `*` for a family; a parenthetical note naming the framework and version is ignored by the linter but helps the next reader. The linter exempts matching classes in markup and in CSS selectors, and stops counting them against the four-token limit. Without the declaration they are errors — the exemption must be claimed, not assumed, exactly like `/* data */` in §4.1.
5. **Never rename vendor classes and never fork their CSS.** To restyle, add your own token class alongside: `class="btn _cssCLASS_btn_bulk_action_"`.
6. **Degrade, don't depend.** A webfont sits in front of the system stack; a library is feature-detected before use (`if (window.Chart)`). A CDN outage may make the page plainer, never broken. The review checklist asks about this.

### 9.2 Vendoring for guaranteed availability

When a project must survive an outage — or must not depend on a third party staying reachable — copy the published artifact into the project instead of linking it. The logic is the same as §9.1: you claim an exemption, and the linter holds you to it.

```text
projects/vendored/
├── index.html
├── app.css
├── app.js
└── vendor/
    ├── VENDORS.md
    ├── bootstrap.min.css
    └── tiny-lib.min.js
```

Declared once, in `index.html`, next to the vendor class declaration:

```html
<!-- VENDOR FILES: vendor/ (bootstrap 5.3.3, tiny-lib 1.2.0) -->
<link rel="stylesheet" href="vendor/bootstrap.min.css">
<script src="vendor/tiny-lib.min.js"></script>
```

Provenance recorded in `vendor/VENDORS.md`:

```markdown
# Vendored files

Third-party artifacts shipped with this project so it works offline. Never edited.

| file | package | version | source | sha256 |
| --- | --- | --- | --- | --- |
| vendor/bootstrap.min.css | bootstrap | 5.3.3 | https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css | 4f1c…e9 |
| vendor/tiny-lib.min.js | tiny-lib | 1.2.0 | https://cdn.example.com/tiny-lib@1.2.0/tiny-lib.min.js | 8ab2…17 |
```

The rules:

1. **Everything under a declared vendor path is third-party.** Exempt from the token grammar, the FILE INDEX header, the member rules, the minified-file ban and the size ceiling. You do not rename vendored code, and the convention does not ask you to.
2. **Declaring the path binds you.** Every file inside it must appear in `VENDORS.md`, and its sha256 must match the bytes on disk. A mismatch means someone edited a shipped artifact: replace it from source rather than patching it. This is what turns "we vendored it" into a checkable claim rather than a hopeful one.
3. **Vendored files are still loaded by `index.html`** and still reachability-checked. A vendored file nothing loads is dead weight — delete it.
4. **One source of truth per dependency.** Do not vendor Bootstrap *and* link it from a CDN. Vendoring is the option that guarantees availability; a CDN link is the option that stays current by itself. Pick one and say so.
5. **Vendor class names still need `VENDOR CLASSES`** (§9.1). A file being local does not make its classes yours.
6. **Upgrading is one commit**: replace the artifact, update the hash and version in `VENDORS.md`, and the `VENDOR FILES` note in `index.html`. The hash is a hex SHA-256 of the exact bytes; where the CDN publishes SRI, verify you received the same bytes before recording it.
7. **`VENDORS.md` is yours.** It is hand-written, so it is the one file inside the vendor folder that is meant to be edited.

A project with everything vendored works from `file://` with the network off. A project with everything on a CDN works as long as the CDN does, and §9.1 requires it to degrade rather than break. Both are legitimate; mixing them per dependency is not.

---

## 10. Accessibility floor

1. Keyboard reachable: every interactive element responds to `Enter` and/or `Space`.
2. Visible `:focus-visible` styling, derived from `:root` tokens.
3. Contrast ≥ 4.5:1 for body text.
4. `label` (or `aria-label`) on every input; `aria-live="polite"` on values that change without focus moving — announce from `render()`.
5. Live regions, dialogs and label/control pairs are wired through `_cssID_` tokens so the ARIA link is greppable.

---

## 11. Amending this convention

Semver, changed by proposal rather than drift.

- **Patch** — clarification, typo, example fix.
- **Minor** — new rule, or a new domain (also update the regexes in §4 and `lint_convention.py`).
- **Major** — anything that invalidates existing files, including redefining an existing domain.

To add a domain you must show that none of the ten fits, that three projects would use it, and which name style it takes. A token invented inside one project is a bug, not an extension. Forking the convention per project is forbidden: a project that cannot comply leaves the repo.

---

## 12. Enforcement

### 12.1 The linter

```bash
python3 lint_convention.py .                  # every project in the repo
python3 lint_convention.py projects/kanban    # one project (recursively)
python3 lint_convention.py . --strict-js      # tokenise function-scope names too
python3 tests/run_tests.py                    # the linter's own regression suite
python3 tests/browser_check.py                # run both example projects in Chromium
```

Enforcement is two programs, split where the technique changes, plus a
behavioural check that is not part of the pass/fail gate:

- **`lint_convention.py`** — layout, reachability, HTML attributes, CSS, vendor manifests. Text scanning is adequate for markup and stylesheets at this scale.
- **`lint_js.cjs`** — every script, **parsed with acorn**, not pattern-matched. JavaScript semantics cannot be recovered from text: member definitions, quoted and computed keys, `Object.assign` targets, `Object.defineProperty`, optional chaining, generator methods and destructuring are all invisible to a regex, and a regex scanner therefore reports a clean run over code it never examined.
- **`tests/browser_check.py`** — the third program, and the only one that executes anything: it serves the repository, drives both example projects in headless Chromium and asserts what a user sees — add, remove, cancel with Esc, locale switch, reload, the v1→v2 migration, validation text, focus after a skip link. It needs `playwright`; without it, it says **skip** rather than pretending to pass. It covers the reference projects, not your project (see §12.3).
- **`tools/vendor/acorn.js`** — the parser, vendored and hashed in `tools/VENDORS.md`, following the same discipline this document imposes on projects (§9.2). No `node_modules`, no install step. Requires Python 3.9+ and Node 18+; if either is missing the linter reports a **tooling error**, never a pass.

It checks, across every file of a project: one HTML entry point · every `.css`/`.js` loaded by `index.html`, every reference resolvable (query strings and anchors stripped) · token grammar on every class, id and custom property, with the 2–32 character name rule · snake_case in every domain · every module-scope JS declaration tokenised, its domain matching the keyword used, and unique project-wide · every method, class field, object key, `Object.assign`/`defineProperty` member and member assignment on a project-defined object tokenised, with `/* data */` as the only exemption · no module-scope destructuring, no local shadowing a token · no module scripts, `eval`, `new Function`, `document.write`, `with` · selector strings checked against the markup, and `setProperty` against declared custom properties · undefined custom properties · a custom property declared in exactly one file · FILE INDEX headers present and complete in both directions, for files only — inline blocks are checked exactly like files but need no header · no `!important` outside utilities · no `style=`, `on*=`, minified files you authored · local `@import` rejected, CDN `@import` allowed · `http://` rejected, unpinned and SRI-less CDN tags warned · vendored paths declared and hashed, every vendored file listed and byte-identical · the namespace-declaring script loads first · one stem not split across JS domains · no token used that nothing declares (a typo resolves to nothing, silently, at runtime) · every literal written into a user-facing sink rejected, copy references resolved project-wide, unused copy entries reported, locale sets consistent across a section.

Exit codes: **0** every project checked and compliant; **1** a violation — *or nothing was checked at all*. A run that finds no project is not a pass. `tests/fixtures/` holds deliberately broken projects and is skipped by repo-wide runs.

### 12.2 Review checklist

What the linter cannot judge:

- [ ] Does a token mean the same thing in every file that uses it?
- [ ] Would a new contributor find the file they need from `index.html` alone?
- [ ] Does every state token have a matching ARIA state?
- [ ] Are locals and parameters plainly named, with no shadowing of a module token?
- [ ] Is each third-party dependency either vendored (works offline) or CDN-linked with graceful degradation — never both, never neither?
- [ ] Does a vendored file still match its recorded hash after the last person touched the project?
- [ ] Do the translations read like the interface, not like the English sentence with words swapped out? Do plural forms, date order and currency spacing match each locale?
- [ ] Is a copy key named for what it says (`_copy_note_one_`), not for where it appears (`_copy_div_3_`)?

---

### 12.3 What a PASS does not guarantee

The linter is a proof of syntax, not of intent. A green run means the mechanical rules held over the code it could see. It does not mean:

1. **Vendored code was checked** — vendor paths are exempt by design (§9.2); the hash proves the bytes are unedited, not that the code is safe or correct.
2. **A token means the same thing in two files.** Uniqueness is enforced; shared meaning is not.
3. **Any name is the name you would have guessed.** That is the reviewer's job (§12.2).
4. **Anything runs.** Nothing is executed or type-checked: a shadowed global, a selector assembled from a variable, a logic bug, a broken cascade — all invisible.
5. **The CSS section was fully enforced.** Specificity ceiling, `@layer` placement and colour literals in component rules are stated rules that are not machine-checked; only `!important` is reported.
6. **The accessibility floor held** (§10). No ARIA, contrast, focus or keyboard checks exist.
7. **A dynamically built name was caught.** Computed keys and computed method names are reported as warnings, because the linter can see the construction but not the result; §4.4 bans them outright.
8. **Inline `<style>`/`<script>` blocks follow the FILE INDEX rule** — they are exempt, being part of `index.html` rather than files.
9. **The example projects still work.** `tests/browser_check.py` proves that for `projects/counter/` and `projects/ledger/`. Nothing in the linter runs your code, so a project of yours that PASSes has never been executed by anything — a token can resolve to nothing, a listener can attach to a null node, a promise can never settle. The token-resolution check (§12.1) catches the first of those and nothing catches the rest.
10. **Every piece of user-facing text came from a copy section.** §8.1 catches literals at the point they are written into a sink, and the check is lexical: a string containing letters. Text assembled in a helper, stored, and assigned later passes as a variable; a literal of pure punctuation (`" — "`) passes; and text a template engine or a vendored library injects is beyond reach.

## Appendix A — The `counter` project: the smallest complete example

Four interlinked files. `store.js` declares the project's only global; `counter.js` consumes it; `counter.css` owns every styling name; `index.html` wires the three together.

```text
projects/counter/
├── index.html
├── counter.css
├── store.js
└── counter.js
```

**`index.html`**

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Counter — reference project</title>
<link rel="stylesheet" href="counter.css">
</head>
<body>
  <main class="_cssCLASS_shell_">
    <h1>Counter</h1>

    <output
      class="_cssCLASS_counter_out_"
      id="_cssID_counter_out_"
      aria-live="polite"></output>

    <p class="_cssCLASS_counter_note_" id="_cssID_counter_note_"></p>

    <div class="_cssCLASS_row_">
      <button type="button" class="_cssCLASS_btn_ _cssCLASS_btn_dec_">− step</button>
      <button type="button" class="_cssCLASS_btn_ _cssCLASS_btn_primary_ _cssCLASS_btn_inc_">+ step</button>
    </div>

    <label class="_cssCLASS_row_" for="_cssID_inp_step_">
      <span>Step</span>
      <input
        class="_cssCLASS_inp_step_"
        id="_cssID_inp_step_"
        type="number"
        min="1"
        max="10"
        value="1">
    </label>

    <button type="button" class="_cssCLASS_btn_ _cssCLASS_btn_reset_">Reset</button>
  </main>

  <script src="store.js"></script>
  <script src="counter.js"></script>
</body>
</html>
```

**`counter.css`**

```css
/* FILE INDEX — counter.css
   ROLE      all styling for the counter
   DECLARES  --_cssVAR_ink_       --_cssVAR_muted_    --_cssVAR_paper_
             --_cssVAR_line_      --_cssVAR_accent_    --_cssVAR_space_sm_
             --_cssVAR_space_md_  --_cssVAR_space_lg_  --_cssVAR_radius_
*/

:root {
  --_cssVAR_ink_: #14161a;
  --_cssVAR_muted_: #5a6070;
  --_cssVAR_paper_: #f7f8fa;
  --_cssVAR_line_: #d5d9e0;
  --_cssVAR_accent_: #2552e0;
  --_cssVAR_space_sm_: 0.5rem;
  --_cssVAR_space_md_: 1rem;
  --_cssVAR_space_lg_: 1.5rem;
  --_cssVAR_radius_: 10px;
}

*, *::before, *::after { box-sizing: border-box; }

body {
  margin: 0;
  min-height: 100vh;
  display: grid;
  place-items: center;
  background: var(--_cssVAR_paper_);
  color: var(--_cssVAR_ink_);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}

:focus-visible {
  outline: 2px solid var(--_cssVAR_accent_);
  outline-offset: 2px;
}

._cssCLASS_shell_ {
  display: grid;
  gap: var(--_cssVAR_space_md_);
  padding: var(--_cssVAR_space_lg_);
  border: 1px solid var(--_cssVAR_line_);
  border-radius: var(--_cssVAR_radius_);
  background: #fff;
  text-align: center;
  min-width: 18rem;
}

._cssCLASS_counter_out_ {
  font-size: 3rem;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}

._cssCLASS_counter_note_ {
  margin: 0;
  font-size: 0.9rem;
  color: var(--_cssVAR_muted_);
}

._cssCLASS_row_ {
  display: flex;
  gap: var(--_cssVAR_space_sm_);
  justify-content: center;
  align-items: center;
}

._cssCLASS_inp_step_ {
  width: 4rem;
  padding: var(--_cssVAR_space_sm_);
  border: 1px solid var(--_cssVAR_line_);
  border-radius: var(--_cssVAR_radius_);
  font: inherit;
}

._cssCLASS_btn_ {
  padding: var(--_cssVAR_space_sm_) var(--_cssVAR_space_md_);
  border: 1px solid var(--_cssVAR_line_);
  border-radius: var(--_cssVAR_radius_);
  background: #fff;
  font: inherit;
  cursor: pointer;
}

._cssCLASS_btn_:hover { border-color: var(--_cssVAR_ink_); }

._cssCLASS_btn_:disabled { opacity: 0.45; cursor: not-allowed; }

._cssCLASS_btn_primary_ {
  background: var(--_cssVAR_accent_);
  border-color: var(--_cssVAR_accent_);
  color: #fff;
}
```

**`store.js`**

```js
/* FILE INDEX — store.js
   ROLE      persistence helpers, exposed through the shared namespace
   DECLARES  _jsVAR_app_         the one global this project creates
             _jsPROP_load_json_  read a JSON value with a fallback
             _jsPROP_save_json_  write a JSON value, ignoring quota errors
*/

"use strict";

var _jsVAR_app_ = {};

(() => {
  _jsVAR_app_._jsPROP_load_json_ = (key, fallback) => {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return fallback;
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : fallback;
    } catch {
      return fallback;
    }
  };

  _jsVAR_app_._jsPROP_save_json_ = (key, value) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* private mode: keep working, just don't persist */
    }
  };
})();
```

**`counter.js`**

```js
/* FILE INDEX — counter.js
   ROLE      counter behaviour: state, render, event wiring
   DECLARES  _jsCONST_counter_copy_  every user-facing string this script renders
             _jsCONST_store_key_     localStorage key for this app
             _jsCONST_defaults_      frozen default state
             _jsCONST_min_step_      smallest allowed step
             _jsCONST_max_step_      largest allowed step
             _jsVAR_state_           the single source of truth
             _jsCONST_out_node_      <output> showing the current value
             _jsCONST_note_node_     the line of text under it
             _jsCONST_btn_inc_       increment button
             _jsCONST_btn_dec_       decrement button
             _jsCONST_btn_reset_     reset button
             _jsCONST_inp_step_      step input
             _jsFUNC_note_text_()    pick the copy entry that fits a count
             _jsFUNC_commit_()       persist, then render
             _jsFUNC_nudge_()        add or subtract one step
             _jsFUNC_set_step_()     clamp and store a new step size
             _jsFUNC_reset_()        return the value to zero
             _jsFUNC_render_()       draw state into the DOM
*/

"use strict";

(() => {
  /* ── copy: the only place this file spells words the user reads ────── */
  const _jsCONST_counter_copy_ = {
    _copy_note_none_: "No clicks yet",
    _copy_note_one_: "1 click",
    _copy_note_many_: "clicks",
  };

  const _jsCONST_store_key_ = "_store_counter_state_";
  const _jsCONST_defaults_ = /* data */ Object.freeze({ v: 1, count: 0, step: 1 });
  const _jsCONST_min_step_ = 1;
  const _jsCONST_max_step_ = 10;

  let _jsVAR_state_ = /* data */ _jsVAR_app_._jsPROP_load_json_(_jsCONST_store_key_, { ..._jsCONST_defaults_ });

  const _jsCONST_out_node_ = document.getElementById("_cssID_counter_out_");
  const _jsCONST_note_node_ = document.getElementById("_cssID_counter_note_");
  const _jsCONST_inp_step_ = document.getElementById("_cssID_inp_step_");
  const _jsCONST_btn_inc_ = document.querySelector("._cssCLASS_btn_inc_");
  const _jsCONST_btn_dec_ = document.querySelector("._cssCLASS_btn_dec_");
  const _jsCONST_btn_reset_ = document.querySelector("._cssCLASS_btn_reset_");

  /* ── state changes ───────────────────────────────────────── */

  function _jsFUNC_commit_() {
    _jsVAR_app_._jsPROP_save_json_(_jsCONST_store_key_, _jsVAR_state_);
    _jsFUNC_render_();
  }

  function _jsFUNC_nudge_(direction) {
    _jsVAR_state_.count += direction * _jsVAR_state_.step;
    _jsFUNC_commit_();
  }

  function _jsFUNC_set_step_(value) {
    const clamped = Math.min(_jsCONST_max_step_, Math.max(_jsCONST_min_step_, Number(value) || 1));
    _jsVAR_state_.step = clamped;
    _jsFUNC_commit_();
  }

  function _jsFUNC_reset_() {
    _jsVAR_state_.count = 0;
    _jsFUNC_commit_();
  }

  /* ── copy selection ──────────────────────────────────────── */

  function _jsFUNC_note_text_() {
    const count = _jsVAR_state_.count;
    if (count === 0) return _jsCONST_counter_copy_._copy_note_none_;
    if (count === 1) return _jsCONST_counter_copy_._copy_note_one_;
    return `${count} ${_jsCONST_counter_copy_._copy_note_many_}`;
  }

  /* ── render ──────────────────────────────────────────────── */

  function _jsFUNC_render_() {
    _jsCONST_out_node_.textContent = String(_jsVAR_state_.count);
    _jsCONST_note_node_.textContent = _jsFUNC_note_text_();
    _jsCONST_inp_step_.value = String(_jsVAR_state_.step);
    _jsCONST_btn_dec_.disabled = _jsVAR_state_.count === 0;
  }

  /* ── wiring ──────────────────────────────────────────────── */

  _jsCONST_btn_inc_.addEventListener("click", () => _jsFUNC_nudge_(1));
  _jsCONST_btn_dec_.addEventListener("click", () => _jsFUNC_nudge_(-1));
  _jsCONST_btn_reset_.addEventListener("click", () => _jsFUNC_reset_());
  _jsCONST_inp_step_.addEventListener("input", (event) => _jsFUNC_set_step_(event.target.value));

  _jsFUNC_render_();
})();
```

Verify: `python3 lint_convention.py .` → `PASS projects/counter/`.

---

## Appendix B — The `ledger` project: a full example

`projects/ledger/` is the same convention applied to an app with a form, a
list, a summary, two languages, a confirmation dialog and stored state —
1086 lines of code across eight files, plus 18 vendored lines. Read it when Appendix A's counter leaves a
question open; `projects/counter/` stays the smallest thing that passes.

```
projects/ledger/
├── index.html                    147  page, inline tokens, inline bootstrap, CDN + vendor links
├── styles/base.css                51  document defaults, the two font stacks
├── styles/ledger.css             336  layout and every component
├── vendor/
│   ├── VENDORS.md                  9  package, version, source, sha256
│   └── modern-normalize.min.css    8  third-party bytes, exempt from every naming rule
├── core.js                        75  namespace toolbox: locale, text, money, date, uid, storage
├── expense.js                     46  _jsCLASS_expense_ — one record and its views
├── ledger.js                      51  _jsCLASS_ledger_ — add, remove, find, total, ratio
├── view.js                       149  rendering: rows from a <template>, summary, dialog
└── app.js                        229  bootstrap: migrate, wire, translate, boot
```

**What it demonstrates, and where to look:**

| Aspect | Where | Section |
| --- | --- | --- |
| Page-level tokens in an inline `<style>`, consumed by linked files | `index.html` | §3, §5 |
| An inline `<script>` that must run first, and does | `index.html` head | §2, §6.2 |
| Namespace declared once, extended by two later files | `index.html`, `core.js`, `view.js` | §6.2 |
| `_jsCLASS_` with `_jsPROP_` fields and `_jsMETHOD_` methods | `expense.js`, `ledger.js` | §4.1, §6.3 |
| Two copy sections, keys resolving project-wide | `view.js`, `app.js` | §8.1 |
| Locale maps with matched locale sets, switched at runtime | both copy sections | §8.1 |
| Data with plain keys: the persisted record, the v1 → v2 migration | `expense.js`, `app.js` | §4, §8 |
| A data-keyed lookup that is *not* an object member | `view.js` (the `Map`) | §4, §6.3 |
| Rows built by cloning a `<template>`, never by `innerHTML` | `view.js`, `index.html` | §6.2, §7 |
| A CDN font, pinned and integrity-checked, with a system fallback | `index.html` | §9.1 |
| A vendored stylesheet, hashed in `VENDORS.md` | `vendor/` | §9.2 |
| Focus after a skip, a `role=alert` error line, `progressbar`, a native `<dialog>` | `index.html`, `view.js`, `app.js` | §10 |
| No `alert`, `confirm` or `prompt` anywhere: the dialog asks, Esc cancels | `view.js` | §8.1 |

Run it: serve the repository root (`python3 -m http.server`) and open
`/projects/ledger/`. Both this project and the counter are checked in a real
browser by `tests/browser_check.py` — 31 checks covering add, remove, cancel,
locale switch, persistence, the migration, validation and focus.

### B.1 The bootstrap is inline because the locale must land before paint

```html
<script>
  "use strict";
  var _jsVAR_app_ = {};        ← the one global, first script on the page
  let _jsVAR_locale_ = "en";   ← read by every later file

  (() => {
    try {
      const stored = localStorage.getItem("_store_ledger_locale_");
      if (stored === "es") _jsVAR_locale_ = "es";
    } catch { /* private mode or file:// — the default stands */ }
    document.documentElement.lang = _jsVAR_locale_;
  })();
</script>
```

A linked file would work too, but a browser paints the first frame before it
arrives, so the page would flash the wrong language. This is the honest reason
to break the "put your code in files" habit, and it is why inline blocks
are equal citizens rather than a grudging exception (§2).

Note the asymmetry the format forces: the inline block reads the bare tag from
storage because it cannot call `_jsPROP_load_json_` yet, so
`_jsPROP_set_locale_` writes the bare tag too. Two files, one format — a real
coupling, commented in both places.

### B.2 Two copy sections, one flat key namespace

`app.js` owns the shell, `view.js` owns what it renders:

```js
/* app.js */
const _jsCONST_shell_copy_ = {
  _copy_app_title_: { en: "Ledger", es: "Libro de gastos" },
  _copy_add_: { en: "Add expense", es: "Añadir gasto" },
  _copy_error_amount_: { en: "Enter an amount of at least 1 peso.",
                         es: "Escribe un monto de al menos 1 peso." },
  // …
};
```

Splitting by file keeps each section next to the code that reads it, and keys
stay project-global so a translator gets one list. The cost is visible in the
appendix you are reading: **a new locale means visiting every file that owns a
copy section**, and the linter will not let you add a locale to one entry and
forget the others (§8.1 rule 4) — which is exactly what you want it to do.

### B.3 Static markup, translated: the pair table

Markup keeps English text as the no-JS fallback, and a table says which copy
entry replaces it:

```js
const _jsCONST_label_pairs_ = [
  ["_cssID_app_title_", _jsCONST_shell_copy_._copy_app_title_],
  ["_cssID_hint_amount_", _jsCONST_shell_copy_._copy_hint_amount_],
  // …
];
```

Two deliberate choices here. It is a **list of pairs, not an object**: the ids
are already tokens and the entries are already tokens, so fifteen named members
would add fifteen header lines and buy nothing (§6.3). And the duplication of
English text — once in markup, once in copy — is real: markup text is the
fallback for a page whose script never ran, copy is the string a translator
edits. For a single-language page, skip the table and let markup be the
definition, as the counter does.

### B.4 Category ids are data, so they get a `Map`

```js
const _jsCONST_category_labels_ = new Map([
  ["food", _jsCONST_view_copy_._copy_cat_food_],
  // …
]);
```

`food` is not a name this file declares — it is a value the `<select>` and the
store carry. Turning it into `_jsPROP_food_` would mint tokens for user data
and break the moment someone adds a category. The `Map` keeps the ids as data
and the labels as copy entries, which is what both of them actually are (§4).

### B.5 The migration shows what the store key and `/* data */` are for

```js
if (stored.v === 1) {
  return stored.items.map((old) => ({
    id: old.id, amount: old.value, note: old.text, category: "other", when: old.at,
  }));
}
```

The stored shape carries a version, so `_store_ledger_state_` can change once
without losing anyone's data. The migrated record uses **plain keys** because
it is serialised data; `_jsCLASS_expense_` is the tokenised vocabulary the code
reads, and `_jsMETHOD_to_record_()` is the one place that converts between them.

---

## Changelog

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-30 | Initial convention: one-file layout, token grammar, hook manifest, linter. |
| 2.0 | 2026-12-30 | `_jsCLASS_` redefined as *a name declared in JS*, not a behaviour hook; `_jsID_` removed; snake_case for JS names. |
| 6.4 | 2026-12-30 | **A second, fuller reference project.** Adds `projects/ledger/` (Appendix B): two classes, two copy sections with runtime locale switching, a `<template>`-driven list, a native confirmation dialog, a v1→v2 store migration, a pinned SRI-checked CDN font and a hashed vendored stylesheet. Building it exposed one hole in the linter — **a token referenced but declared nowhere was not reported**, so a typo read as an unknown global — now an error. Adds `tests/browser_check.py`, which runs both example projects in headless Chromium against 31 behavioural assertions. |
| 6.3 | 2026-12-30 | **Clarification + fix.** §3 now says outright that inline `<style>`/`<script>` blocks and linked files mix freely, in any number, and that every rule except FILE INDEX applies to inline blocks. Fixed two linter bugs this exposed: an inline block short-circuited the JS checker (skipping every later file and the project-wide section, so violations went unreported), and inline blocks were missing from the script load order, so the namespace-first rule could not see them. |
| 6.2 | 2026-12-30 | **Extension.** New §8.1: user-facing, language-dependent text that a script renders must come from a per-file **copy section** — an object of `_copy_snake_name_` entries declared first in the file — never from literals written into `textContent`, `aria-label`, `alert()` and friends. Adds the `_copy_` token family, locale maps with matched locale sets, and project-wide key resolution including unused-entry reports. Static markup keeps its literal text. |
| 6.1 | 2026-12-30 | **Enforcement rebuilt.** Scripts are now checked by an AST parser (acorn, vendored in `tools/` with its hash) instead of patterns, which closes `Object.assign`, quoted and computed keys, generators, bracket access and optional chaining. Fixed three silent-pass bugs — single-project invocation found nothing, nested projects were never linted, and an empty run exited `0` — and four false positives (attribute selectors, commented-out code, `setProperty`, long `/* data */` expressions). Added: module-script ban, name-length rule, undeclared custom properties, cross-checked FILE INDEX entries, query-string reference resolution, `tests/` regression suite, and §12.3 stating what a PASS does not guarantee. |
| 6.0 | 2026-12-30 | **Breaking.** One name grammar: **snake_case in every domain**. The kebab-in-CSS rule is gone, so a stem is spelled identically in markup, stylesheet and script (`_cssCLASS_btn_primary_` ↔ `_jsCONST_btn_primary_`), `_` is the only separator, and a hyphen can never appear in a token. Existing kebab tokens must be renamed. |
| 5.2 | 2026-12-30 | **Extension.** A declared **vendor path** (§9.2) lets a project guarantee availability by shipping third-party artifacts locally. Vendor files are exempt from the naming rules, must be listed with a sha256 in `vendor/VENDORS.md`, must be byte-identical to what was recorded, and must still be loaded; minified artifacts are allowed there and nowhere else. |
| 5.1 | 2026-12-30 | **Clarification.** CDN loading of fonts, frameworks and libraries is **permitted**, not banned — §8's blanket "no network at runtime" was wrong. New §9.1 sets the conditions: https, pinned versions, SRI where published, `VENDOR CLASSES` declarations for third-party class names, graceful degradation. Local `@import` stays banned; CDN `@import` is allowed. |
| 5.0 | 2026-12-30 | **Extension.** Methods and properties are definitions too: `_jsMETHOD_` (method shorthand in class bodies and object literals, incl. `get`/`set`/`async`/`static`) and `_jsPROP_` (object keys, class fields, assignments onto objects you define). Serialized data — state shape, JSON seed, storage payloads — is the one exemption and must be marked `/* data */` at the declaration. Namespace members are now tokenised instead of plain `camelCase`. |
| 4.0 | 2026-12-30 | **Correction.** The catch-all `_jsCLASS_` domain is gone: JS domains name the definition, mirroring the CSS domains — `_jsCONST_` (const), `_jsVAR_` (let/var), `_jsFUNC_` (function), `_jsCLASS_` (class). The linter verifies the domain against the keyword. Collision scope stays out of the token, documented in the FILE INDEX instead. |
| 3.0 | 2026-12-30 | **Correction.** One HTML entry point, not one file: any number of `.css`, `.js` and asset files may accompany `index.html`, with no rule limiting their presence or usage. File names are out of scope. Tokens are project-global (§4.4, §6.2): names unique across files, one home per custom property, per-file FILE INDEX headers replace the single-file manifest, and the linter now checks reachability, cross-file uniqueness and load order. |
