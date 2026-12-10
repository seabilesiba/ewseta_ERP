/** Scroll-reveal animations for procurement + CEO Office landing pages */
(function () {
    'use strict';

    function revealIfInView(el) {
        var rect = el.getBoundingClientRect();
        var vh = window.innerHeight || document.documentElement.clientHeight;
        return rect.top < vh * 0.92 && rect.bottom > 0;
    }

    function observeRevealTargets(landing, targets, options) {
        if (!targets.length) {
            return;
        }
        if (typeof IntersectionObserver === 'undefined') {
            targets.forEach(function (el) {
                el.classList.add('is-visible');
            });
            return;
        }
        var observer = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('is-visible');
                        observer.unobserve(entry.target);
                    }
                });
            },
            options || { root: null, rootMargin: '0px 0px -8% 0px', threshold: 0.12 }
        );
        targets.forEach(function (el) {
            observer.observe(el);
        });
    }

    function initReveal() {
        var landing = document.querySelector('.ew-landing');
        if (!landing) {
            return;
        }
        var revealNodes = landing.querySelectorAll('.ew-landing-reveal');
        var ceoCards = landing.querySelectorAll('.ew-ceo-card-reveal');
        if (!revealNodes.length && !ceoCards.length) {
            return;
        }
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            revealNodes.forEach(function (el) {
                el.classList.add('is-visible');
            });
            ceoCards.forEach(function (el) {
                el.classList.add('is-visible');
            });
            return;
        }

        landing.classList.add('ew-landing--reveal-active');

        revealNodes.forEach(function (el) {
            if (revealIfInView(el)) {
                el.classList.add('is-visible');
            }
        });

        /* Always wait for scroll-into-view so left/right slide runs (no instant reveal on load). */
        ceoCards.forEach(function (el) {
            el.classList.remove('is-visible');
        });

        var revealToObserve = [];
        revealNodes.forEach(function (el) {
            if (!el.classList.contains('is-visible')) {
                revealToObserve.push(el);
            }
        });

        requestAnimationFrame(function () {
            observeRevealTargets(landing, revealToObserve);
            observeRevealTargets(landing, Array.prototype.slice.call(ceoCards), {
                root: null,
                rootMargin: '0px 0px -6% 0px',
                threshold: 0.18,
            });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initReveal);
    } else {
        initReveal();
    }
})();