/* FILE INDEX — app.js
   ROLE      inline text and a broken copy section
   DECLARES  _jsCONST_page_copy_  _jsCONST_note_node_  _jsFUNC_bad_
*/
"use strict";
(() => {
  const _jsCONST_note_node_ = document.getElementById("_cssID_note_");

  const _jsCONST_page_copy_ = {
    _copy_ok_: "Fine",
    plainKey: "not a token",
    _copy_mixed_: { en: "One" },
    _copy_mixed2_: { en: "One", es: "Uno" },
  };

  function _jsFUNC_bad_() {
    _jsCONST_note_node_.textContent = "Saved successfully";
    _jsCONST_note_node_.setAttribute("aria-label", "Close dialog");
    alert("Done");
    _jsCONST_note_node_.title = _jsCONST_page_copy_._copy_ghost_;
  }

  _jsFUNC_bad_();
})();
