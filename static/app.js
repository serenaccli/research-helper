document.addEventListener("DOMContentLoaded", function () {
  const root = document.documentElement;
  const themeToggle = document.getElementById("theme-toggle");
  const themeLabel = themeToggle ? themeToggle.querySelector(".theme-toggle-label") : null;

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    localStorage.setItem("eba-theme", theme);
    if (themeLabel) {
      themeLabel.textContent = theme === "dark" ? "Dark mode" : "Light mode";
    }
  }

  if (themeToggle) {
    applyTheme(root.getAttribute("data-theme") || "dark");
    themeToggle.addEventListener("click", function () {
      const nextTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(nextTheme);
    });
  }

  document.querySelectorAll(".generating-form").forEach(function (form) {
    form.addEventListener("submit", function () {
      const button = form.querySelector("button[type='submit']");
      const status = form.parentElement.querySelector(".form-status");
      if (button) {
        button.disabled = true;
        button.textContent = button.dataset.loadingLabel || "Generating...";
        button.classList.add("is-loading");
      }
      if (status) {
        status.hidden = false;
      }
    });
  });

  const revealTargets = document.querySelectorAll("main section, .panel, .community-card, .paper-card, .reading-item");
  revealTargets.forEach(function (item) {
    item.classList.add("reveal");
  });

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("reveal-in");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    revealTargets.forEach(function (item) {
      observer.observe(item);
    });
  } else {
    revealTargets.forEach(function (item) {
      item.classList.add("reveal-in");
    });
  }
});
