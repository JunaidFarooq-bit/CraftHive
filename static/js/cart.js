/**
 * CraftHive — cart.js
 * Handles:
 *   1. Auto-submit quantity inputs on change (cart page)
 *   2. Delete confirmation dialogs
 *   3. Dynamic payment instructions (checkout page — also handled inline)
 *   4. Navbar dropdown accessibility
 *   5. Auto-dismiss flash messages after 5 seconds
 */

document.addEventListener("DOMContentLoaded", function () {
  // ----------------------------------------------------------------
  // 1. AUTO-SUBMIT quantity inputs marked with [data-auto-submit]
  //    Submits the parent form when the value changes.
  //    Debounced 600ms so the user can type without multiple submits.
  // ----------------------------------------------------------------
  let qtyTimer = null;

  document
    .querySelectorAll("input[data-auto-submit]")
    .forEach(function (input) {
      input.addEventListener("change", function () {
        clearTimeout(qtyTimer);
        qtyTimer = setTimeout(function () {
          input.closest("form").submit();
        }, 600);
      });
    });

  // ----------------------------------------------------------------
  // 2. CONFIRM dialogs on buttons/forms with [data-confirm]
  //    Usage: <button data-confirm="Are you sure?">Delete</button>
  // ----------------------------------------------------------------
  document.querySelectorAll("[data-confirm]").forEach(function (el) {
    el.addEventListener("click", function (e) {
      var message = el.dataset.confirm || "Are you sure?";
      if (!window.confirm(message)) {
        e.preventDefault();
        e.stopPropagation();
      }
    });
  });

  // ----------------------------------------------------------------
  // 3. DYNAMIC PAYMENT INSTRUCTIONS (checkout step 2)
  //    Shows the correct payment account block when a radio is selected.
  //    Also handled inline in checkout.html — this is the fallback.
  // ----------------------------------------------------------------
  var radios = document.querySelectorAll('input[name="payment_method"]');
  var accounts = document.querySelectorAll(".payment-account");

  if (radios.length && accounts.length) {
    function showPaymentAccount(method) {
      accounts.forEach(function (el) {
        el.style.display = el.dataset.method === method ? "block" : "none";
      });
    }

    // Hide all on load
    accounts.forEach(function (el) {
      el.style.display = "none";
    });

    radios.forEach(function (radio) {
      radio.addEventListener("change", function () {
        showPaymentAccount(radio.value);
      });
      if (radio.checked) {
        showPaymentAccount(radio.value);
      }
    });
  }

  // ----------------------------------------------------------------
  // 4. NAVBAR DROPDOWN — keyboard accessibility (Enter/Escape)
  // ----------------------------------------------------------------
  var profileBtn = document.getElementById("profile-menu-btn");
  var profileMenu = document.getElementById("profile-menu");

  if (profileBtn && profileMenu) {
    profileBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      var isOpen = profileMenu.style.display === "block";
      profileMenu.style.display = isOpen ? "none" : "block";
      profileBtn.setAttribute("aria-expanded", String(!isOpen));
    });

    // Close on outside click
    document.addEventListener("click", function () {
      profileMenu.style.display = "none";
      profileBtn.setAttribute("aria-expanded", "false");
    });

    // Close on Escape
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        profileMenu.style.display = "none";
        profileBtn.setAttribute("aria-expanded", "false");
        profileBtn.focus();
      }
    });
  }

  // ----------------------------------------------------------------
  // 5. AUTO-DISMISS flash messages after 5 seconds
  // ----------------------------------------------------------------
  document.querySelectorAll(".alert").forEach(function (alert) {
    setTimeout(function () {
      alert.style.transition = "opacity 400ms ease";
      alert.style.opacity = "0";
      setTimeout(function () {
        if (alert.parentNode) alert.parentNode.removeChild(alert);
      }, 400);
    }, 5000);
  });
});
