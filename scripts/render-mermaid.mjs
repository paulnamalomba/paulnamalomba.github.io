#!/usr/bin/env node
// Render Mermaid sources to inline SVG for the docs build (scripts/build-docs.py).
// Reads a JSON array of Mermaid source strings on stdin; writes a JSON array of SVG strings.
// Uses beautiful-mermaid (the engine behind the pretty-mermaid skill) with the site palette.
import { renderMermaidSVG } from "beautiful-mermaid";

const PALETTE = {
  bg: "#ffffff",
  fg: "#152943", // --ink
  line: "#425570", // --ink-soft
  accent: "#214dde", // --blue
  muted: "#52637b", // --muted
  surface: "#eaf0fa", // --paper-deep
  border: "#d5deed", // --line
  font: "Sora",
  transparent: true,
};

let input = "";
for await (const chunk of process.stdin) input += chunk;

const sources = JSON.parse(input);
const svgs = sources.map((source, index) => {
  try {
    return renderMermaidSVG(source, PALETTE)
      // The page already self-hosts Sora (styles/tokens.css); drop the Google Fonts request.
      .replace(/^\s*@import url\([^)]*\);\s*$/m, "");
  } catch (error) {
    console.error(`Mermaid block ${index + 1} failed to render: ${error.message}`);
    process.exit(1);
  }
});

process.stdout.write(JSON.stringify(svgs));
