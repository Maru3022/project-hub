const fs = require("node:fs");
const path = require("node:path");

async function main() {
  const readme = path.resolve(__dirname, "../../README.md");
  const content = fs.readFileSync(readme, "utf8");
  const links = [...new Set(
    content.match(/https:\/\/github\.com\/Maru3022\/[A-Za-z0-9_.-]+/g) || [],
  )].sort();

  if (links.length === 0) {
    throw new Error("No project repository links found in README.md");
  }

  const failures = [];
  for (const link of links) {
    try {
      const response = await fetch(link, {
        method: "HEAD",
        headers: { "User-Agent": "FitFlow-project-hub-CI" },
        signal: AbortSignal.timeout(20_000),
      });
      if (!response.ok) failures.push(`${link}: HTTP ${response.status}`);
    } catch (error) {
      failures.push(`${link}: ${error.message}`);
    }
  }

  if (failures.length > 0) {
    throw new Error(failures.join("\n"));
  }

  console.log(`Validated ${links.length} project repository links.`);
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
