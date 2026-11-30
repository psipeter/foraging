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
  // The keys the browser itself reports down (event.code), tracked on the window, so the game can tell a key Unity still holds from one the participant really holds (InputGuard): a release that
  // reached the page but not Unity (the focus was elsewhere, the mouse capture ended) leaves Unity's key down. Cleared when the window loses focus or the tab is hidden.
  InstallKeyTracker: function () {
    if (window.__fgKeys) {
      return;
    }
    window.__fgKeys = {};
    window.addEventListener("keydown", function (e) { window.__fgKeys[e.code] = true; }, true);
    window.addEventListener("keyup", function (e) { window.__fgKeys[e.code] = false; }, true);
    window.addEventListener("blur", function () { window.__fgKeys = {}; });
    document.addEventListener("visibilitychange", function () { window.__fgKeys = {}; });
  },
  IsKeyDown: function (code) {
    return window.__fgKeys && window.__fgKeys[UTF8ToString(code)] ? 1 : 0;
  }
});
