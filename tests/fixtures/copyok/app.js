/* FILE INDEX — app.js
   ROLE      copy section done right
   DECLARES  _jsCONST_page_copy_  _jsCONST_note_node_  _jsFUNC_note_
*/
"use strict";
(() => {
  const _jsCONST_page_copy_ = {
    _copy_note_zero_: "Nothing yet",
    _copy_note_many_: "items",
    _copy_close_: { en: "Close", es: "Cerrar" },
  };

  const _jsCONST_note_node_ = document.getElementById("_cssID_note_");

  function _jsFUNC_note_(count) {
    if (count === 0) return _jsCONST_page_copy_._copy_note_zero_;
    return `${count} ${_jsCONST_page_copy_._copy_note_many_}`;
  }

  _jsCONST_note_node_.textContent = _jsFUNC_note_(3);
  _jsCONST_note_node_.setAttribute("aria-label", _jsCONST_page_copy_._copy_close_.en);
})();
