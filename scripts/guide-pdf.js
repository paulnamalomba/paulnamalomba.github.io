// "Download PDF" on guide pages: print the guide with the print stylesheet in
// docs-styles.css. The browser's "Save as PDF" keeps text selectable and the
// diagrams vector, and handles guides of any length. The document title is set
// to the guide's file name so the save dialog suggests <GUIDE>.pdf.
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-guide-pdf]");
  if (!button) return;
  const previousTitle = document.title;
  document.title = button.dataset.filename || previousTitle;
  window.addEventListener(
    "afterprint",
    () => (document.title = previousTitle),
    { once: true },
  );
  window.print();
});
