export const active = (status) => status === "running" || status === "queued";
export const euro = (n) =>
  n == null
    ? "Inconnu"
    : n.toLocaleString("fr-FR", { maximumFractionDigits: 6 }) + " €";
export const label = (status) =>
  ({
    needs_review: "À relire",
    approved: "Validée",
    rejected: "Rejetée",
    running: "En cours",
    queued: "En attente",
    failed: "Échec",
    interrupted: "Interrompue",
    cancelled: "Annulée",
  })[status] || "À générer";
export const group = (status) =>
  active(status)
    ? "running"
    : ["approved", "needs_review"].includes(status)
      ? status
      : "draft";
