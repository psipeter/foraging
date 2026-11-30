// Browser helpers for the game (WebGL only).
mergeInto(LibraryManager.library, {
  // Whether the browser itself holds the mouse capture (pointer lock) on the page. Unity's Cursor.lockState does not notice when the
  // browser releases the capture (Escape, switching tabs or windows), so PointerLockGuard asks the page.
  IsPointerLocked: function () {
    return document.pointerLockElement ? 1 : 0;
  },
  // Asks the browser to capture the mouse on the game's canvas. It needs a user gesture a few seconds old at most (Chrome), so the menu click's handler calls it at once,
  // where Unity's own Cursor.lockState request would wait for the next click.
  RequestPointerLock: function () {
    var canvas = document.querySelector("canvas");
    if (canvas && !document.pointerLockElement && canvas.requestPointerLock) {
      var request = canvas.requestPointerLock();
      if (request && request.catch) {
        request.catch(function () {});
      }
    }
  },
  // How many keydown events (event.code, key repeats included) the page has seen for a key since the game began, for PlayerController's input gate: a key Unity holds down that sends a new
  // keydown after the mouse came back is being pressed again by the participant; one that sends none was released unseen. Only counts, nothing is cleared or trusted as "down".
  InstallKeyDownCounter: function () {
    if (window.__fgKeyDowns) {
      return;
    }
    window.__fgKeyDowns = {};
    window.addEventListener("keydown", function (e) { window.__fgKeyDowns[e.code] = (window.__fgKeyDowns[e.code] || 0) + 1; }, true);
  },
  KeyDownCount: function (code) {
    return (window.__fgKeyDowns && window.__fgKeyDowns[UTF8ToString(code)]) || 0;
  }
});
