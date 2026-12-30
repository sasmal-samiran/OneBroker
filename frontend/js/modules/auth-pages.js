import { dashboardPathForRole, signIn, signUp } from "../auth.js";
import { initLayout } from "../common.js";
import { showInlineAlert } from "../utils/notifications.js";

function redirectAfterAuth(profile) {
  const next = new URLSearchParams(window.location.search).get("next");
  if (next && next.startsWith("/") && !next.startsWith("//")) {
    window.location.href = next;
    return;
  }
  window.location.href = dashboardPathForRole(profile.role);
}

function wireLoginForm() {
  const form = document.getElementById("login-form");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const btn = document.getElementById("login-submit-btn");
    btn.disabled = true;
    showInlineAlert("auth-alert", "");

    const fd = new FormData(form);
    try {
      const profile = await signIn({
        email: String(fd.get("email")).trim(),
        password: String(fd.get("password")),
      });
      if (!profile) {
        showInlineAlert("auth-alert", "Login succeeded, but your profile could not be loaded.");
        return;
      }
      redirectAfterAuth(profile);
    } catch (err) {
      showInlineAlert("auth-alert", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
}

function wireRegisterForm() {
  const form = document.getElementById("register-form");
  if (!form) return;

  const initialRole = new URLSearchParams(window.location.search).get("role");
  const roleOptions = form.querySelectorAll(".role-option");
  const setRole = (role) => {
    roleOptions.forEach((opt) => {
      const input = opt.querySelector("input");
      const active = input.value === role;
      input.checked = active;
      opt.classList.toggle("selected", active);
    });
  };
  setRole(initialRole === "owner" ? "owner" : "customer");
  roleOptions.forEach((opt) => {
    opt.addEventListener("click", () => setRole(opt.querySelector("input").value));
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const btn = document.getElementById("register-submit-btn");
    btn.disabled = true;
    showInlineAlert("auth-alert", "");

    const fd = new FormData(form);
    const password = String(fd.get("password"));
    if (password.length < 6) {
      showInlineAlert("auth-alert", "Password must be at least 6 characters.", "error");
      btn.disabled = false;
      return;
    }

    try {
      const result = await signUp({
        fullName: String(fd.get("full_name")).trim(),
        email: String(fd.get("email")).trim(),
        phone: String(fd.get("phone") || "").trim(),
        password,
        accountType: String(fd.get("account_type")) === "owner" ? "owner" : "customer",
      });

      if (result.needsEmailConfirmation) {
        form.reset();
        showInlineAlert(
          "auth-alert",
          "Account created! Please check your email inbox to confirm your email address, then log in.",
          "success"
        );
        return;
      }
      redirectAfterAuth(result.profile);
    } catch (err) {
      showInlineAlert("auth-alert", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
}

(async function init() {
  const { profile, appName } = await initLayout();
  if (document.getElementById("login-form")) {
    document.title = `Log In — ${appName}`;
    if (profile) redirectAfterAuth(profile);
    wireLoginForm();
  } else if (document.getElementById("register-form")) {
    document.title = `Create Account — ${appName}`;
    if (profile) redirectAfterAuth(profile);
    wireRegisterForm();
  }
})();
