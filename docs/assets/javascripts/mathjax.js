window.MathJax = {
  tex: {
    inlineMath: [["\\(", "\\)"], ["$", "$"]],
    displayMath: [["\\[", "\\]"], ["$$", "$$"]],
    processEscapes: true,
    processEnvironments: true
  },
  options: {
    ignoreHtmlClass: ".*|",
    processHtmlClass: "arithmatex"
  },
  startup: {
    ready: () => {
      MathJax.startup.defaultReady();
      // Material's instant navigation replaces the article without a full
      // page load. Re-typeset each fresh article after that replacement.
      if (typeof document$ !== "undefined") {
        let initial = true;
        document$.subscribe(() => {
          // ReplaySubject replays the initial page that defaultReady() already typesets.
          if (initial) {
            initial = false;
            return;
          }
          MathJax.startup.promise = MathJax.startup.promise
            .then(() => {
              MathJax.typesetClear();
              return MathJax.typesetPromise();
            })
            .catch((error) => {
              console.error("MathJax typesetting failed", error);
            });
        });
      }
    }
  }
};
