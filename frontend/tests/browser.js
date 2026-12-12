import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
const dest = new URL("../../data/", import.meta.url).pathname;
await mkdir(dest, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 940 },
  });
  page.setDefaultTimeout(11000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) console.log(r.url(), r.status());
  });
  const btn = (t) => page.getByRole("button", { name: t }).first();
  const click = (t) => btn(t).click();
  const ready = () =>
    page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map((i) => i.decode()));
    });
  const shot = async (n) => {
    await ready();
    await page.screenshot({ path: dest + n + ".png" });
  };
  await page.goto("http://127.0.0.1:8132/");
  await btn(/Léo/).waitFor();
  await shot("library");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("phone");
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.setViewportSize({ width: 1366, height: 900 });
  await click(/Léo/);
  await btn(/Comparer les/).waitFor();
  await shot("story");
  await click(/Comparer les/);
  await page.locator(".pair .panel h3").nth(1).waitFor();
  await shot("branches");
  await click(/Ouvrir cette branche/);
  await btn(/Valider la version/).waitFor();
  await shot("review");
  await click(/Version 1 ·/);
  await page
    .getByText("Moustache est un chat noir.", { exact: true })
    .waitFor();
  await click(/Version 2 ·/);
  await ready();
  const pdf = await page.pdf({
    path: dest + "lettre.pdf",
    preferCSSPageSize: true,
    printBackground: true,
  });
  assert.equal(pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)?.length, 2);
  await click(/Valider la version/);
  await click(/Voir la mémoire actualisée/);
  await page.getByText("Révision 1", { exact: false }).waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "Comparaison, correction, PDF de deux pages, validation et mémoire vérifiés.",
  );
} finally {
  await browser.close();
}
