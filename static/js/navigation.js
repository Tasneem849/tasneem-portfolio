(() => {
    const toggle = document.querySelector("[data-menu-toggle]");
    const menu = document.getElementById("primary-navigation");
    const closeBackdrop = document.querySelector("[data-nav-close]");
    if (!toggle || !menu) return;

    function setOpen(open, returnFocus = false) {
        document.body.classList.toggle("nav-open", open);
        toggle.setAttribute("aria-expanded", String(open));
        toggle.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
        toggle.setAttribute("title", open ? "Close navigation menu" : "Open navigation menu");
        if (open) {
            menu.querySelector("a")?.focus();
        } else if (returnFocus) {
            toggle.focus();
        }
    }

    toggle.addEventListener("click", () => {
        setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });
    closeBackdrop?.addEventListener("click", () => setOpen(false, true));
    menu.addEventListener("click", (event) => {
        if (event.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
            setOpen(false, true);
        }
    });
    window.addEventListener("resize", () => {
        if (window.matchMedia("(min-width: 681px)").matches) setOpen(false);
    });
})();
