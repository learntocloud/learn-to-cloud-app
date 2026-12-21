// Scrollspy for the lesson index rail's "On this page" list: the active
// entry is the last heading scrolled past the top of the viewport.
// Re-initializes after HTMX body swaps so it survives hx-boost navigation.
(function() {
    var ticking = false;

    function setActive(id) {
        var toc = document.getElementById("lesson-toc");
        if (!toc) return;
        toc.querySelectorAll("a[aria-current]").forEach(function(link) {
            link.removeAttribute("aria-current");
        });
        var active = toc.querySelector('a[href="#' + CSS.escape(id) + '"]');
        if (active) active.setAttribute("aria-current", "true");
    }

    function update() {
        ticking = false;
        var toc = document.getElementById("lesson-toc");
        var article = document.querySelector("article.lesson-content");
        if (!toc || !article) return;
        var headings = article.querySelectorAll("h2[id], h3[id]");
        if (!headings.length) return;

        var active = headings[0];
        for (var i = 0; i < headings.length; i++) {
            if (headings[i].getBoundingClientRect().top <= 120) {
                active = headings[i];
            } else {
                break;
            }
        }
        // At the very bottom of the page, highlight the final section.
        if (
            window.innerHeight + window.scrollY >=
            document.documentElement.scrollHeight - 4
        ) {
            active = headings[headings.length - 1];
        }
        setActive(active.id);
    }

    function onScroll() {
        if (!ticking) {
            ticking = true;
            requestAnimationFrame(update);
        }
    }

    function init() {
        window.removeEventListener("scroll", onScroll);
        window.removeEventListener("resize", onScroll);
        if (
            document.getElementById("lesson-toc") &&
            document.querySelector("article.lesson-content")
        ) {
            window.addEventListener("scroll", onScroll, { passive: true });
            window.addEventListener("resize", onScroll);
            update();
        }
    }

    document.addEventListener("DOMContentLoaded", init);
    document.addEventListener("htmx:afterSettle", init);
})();
