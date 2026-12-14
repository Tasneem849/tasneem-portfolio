(() => {
    const root = document.documentElement;
    const storageKey = "portfolio-theme";
    const themeColor = document.querySelector('meta[name="theme-color"]');
    const toggleButtons = document.querySelectorAll("[data-theme-toggle]");

    function applyTheme(theme, savePreference = false) {
        root.dataset.theme = theme;
        const nextTheme = theme === "dark" ? "light" : "dark";
        const themeLabel = `${nextTheme[0].toUpperCase()}${nextTheme.slice(1)} theme`;

        toggleButtons.forEach((button) => {
            button.setAttribute("aria-label", `Switch to ${nextTheme} theme`);
            button.setAttribute("title", `Switch to ${nextTheme} theme`);
            const label = button.querySelector("[data-theme-label]");
            if (label) label.textContent = themeLabel;
        });

        if (themeColor) themeColor.setAttribute("content", theme === "light" ? "#f4f7fb" : "#08111f");
        if (savePreference) {
            try { localStorage.setItem(storageKey, theme); } catch (error) {}
        }
    }

    const initialTheme = root.dataset.theme === "light" ? "light" : "dark";
    applyTheme(initialTheme);

    toggleButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
            applyTheme(nextTheme, true);
        });
    });
})();
