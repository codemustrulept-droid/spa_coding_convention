/* FILE INDEX — app.js
   ROLE      constructs only a parser can see
   DECLARES  _jsVAR_ns_  _jsCLASS_thing_  _jsPROP_value_
*/
"use strict";
(() => {
  let _jsVAR_ns_ = {};
  Object.assign(_jsVAR_ns_, { undeclaredKey: 2 });
  _jsVAR_ns_["bracketKey"] = 3;
  Object.defineProperty(_jsVAR_ns_, "definedKey", { value: 1 });
  class _jsCLASS_thing_ {
    _jsPROP_value_ = 0;
    *gen() { yield 1; }
    "quoted"() { return 1; }
    reset() { this.raw = 0; }
  }
})();
