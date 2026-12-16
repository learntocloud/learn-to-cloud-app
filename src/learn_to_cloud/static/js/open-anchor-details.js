/**
 * Alpine ``openAnchorDetails`` component: opens the <details> that holds the
 * URL hash target, so links to collapsed content land on that content.
 */
document.addEventListener('alpine:init', () => {
    Alpine.data('openAnchorDetails', () => ({
        init() {
            this.reveal();
        },
        reveal() {
            const id = decodeURIComponent(window.location.hash.slice(1));
            const target = id ? document.getElementById(id) : null;
            if (!target || !this.$el.contains(target)) return;
            const details = target.closest('details');
            if (details) details.open = true;
            target.scrollIntoView();
        },
    }));
});
