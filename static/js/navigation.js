(() => {
    const toggle = document.querySelector("[data-menu-toggle]");
    const menu = document.getElementById("primary-navigation");
    const closeBackdrop = document.querySelector("[data-nav-close]");
    if (!toggle || !menu) return;
    const navigation = toggle.closest(".site-nav");

    function getNavigationControls() {
        return [...navigation.querySelectorAll("a[href], button:not([disabled])")].filter((element) => {
            const style = window.getComputedStyle(element);
            return element.tabIndex >= 0
                && style.visibility !== "hidden"
                && style.display !== "none"
                && element.getClientRects().length > 0;
        });
    }

    function setOpen(open, returnFocus = false) {
        document.body.classList.toggle("nav-open", open);
        [...document.body.children].forEach((element) => {
            if (element !== navigation && !element.matches("script")) element.inert = open;
        });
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
        const isOpen = toggle.getAttribute("aria-expanded") === "true";
        if (event.key === "Escape" && isOpen) {
            setOpen(false, true);
            return;
        }
        if (event.key !== "Tab" || !isOpen) return;

        const controls = getNavigationControls();
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (!first || !last) {
            event.preventDefault();
            toggle.focus();
        } else if (!navigation.contains(document.activeElement)) {
            event.preventDefault();
            first.focus();
        } else if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });
    document.addEventListener("focusin", (event) => {
        if (toggle.getAttribute("aria-expanded") === "true" && !navigation.contains(event.target)) {
            menu.querySelector("a")?.focus();
        }
    });
    window.addEventListener("resize", () => {
        if (window.matchMedia("(min-width: 681px)").matches) setOpen(false);
    });
})();
