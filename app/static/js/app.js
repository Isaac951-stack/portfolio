document.addEventListener("DOMContentLoaded", function () {
  var invalidContact = document.querySelector("#contact.has-validation-errors");
  if (invalidContact) invalidContact.scrollIntoView({ behavior: "smooth", block: "start" });

  document.querySelectorAll('a[href^="#"]').forEach(function (link) {
    link.addEventListener("click", function (event) {
      var target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      var menu = document.querySelector(".navbar-collapse.show");
      if (menu && window.bootstrap) bootstrap.Collapse.getOrCreateInstance(menu).hide();
    });
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  var toggle = document.querySelector(".sidebar-toggle");
  var sidebar = document.querySelector(".admin-sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      sidebar.classList.toggle("is-open");
    });
    document.addEventListener("click", function (event) {
      if (window.innerWidth < 992 && sidebar.classList.contains("is-open") &&
          !sidebar.contains(event.target) && !toggle.contains(event.target)) {
        sidebar.classList.remove("is-open");
      }
    });
  }

  document.querySelectorAll('input[type="file"]').forEach(function (input) {
    input.addEventListener("change", function () {
      input.parentElement.querySelectorAll(".upload-preview").forEach(function (preview) {
        preview.remove();
      });
      Array.from(input.files || []).forEach(function (file) {
        if (!file.type.startsWith("image/")) return;
        var preview = document.createElement("img");
        preview.className = "form-preview upload-preview";
        preview.alt = "Selected image preview";
        preview.src = URL.createObjectURL(file);
        input.parentElement.appendChild(preview);
      });
    });
  });
});
