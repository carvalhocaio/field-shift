export const GOAL_LABELS: Record<string, string> = {
  renda: "Renda",
  agua: "Água",
  solo: "Solo e palha",
  pragas: "Pragas",
  nitrogenio: "Nitrogênio",
  forragem: "Pasto",
};

export const STEP_LABELS: Record<string, string> = {
  intake: "Lendo a mensagem",
  gate: "Conferindo se dá para analisar",
  ask: "Preparando uma pergunta",
  answer: "Respondendo à pergunta",
  extract: "Extraindo o perfil do talhão",
  check: "Conferindo o perfil",
  analyze: "Organizando a análise",
  climate: "Clima (IMERG e POWER)",
  vegetation: "Vegetação (MODIS e HLS)",
  patches: "Manchas no talhão (HLS 30 m)",
  soil: "Solo (SMAP L4)",
  groundwater: "Água subterrânea (GRACE-FO)",
  nasa_data: "Juntando os dados da NASA",
  rotations: "Comparando as rotações",
  strategist: "Escrevendo o relatório",
  reviewer: "Revisando o relatório",
};

const MONTH_NAMES = [
  "",
  "jan",
  "fev",
  "mar",
  "abr",
  "mai",
  "jun",
  "jul",
  "ago",
  "set",
  "out",
  "nov",
  "dez",
];

export function monthName(month: number): string {
  return MONTH_NAMES[month] ?? String(month);
}

function isFiniteNumber(value: number | null | undefined): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function formatNumber(
  value: number | null | undefined,
  digits = 1
): string {
  if (!isFiniteNumber(value)) return "—";
  return value.toLocaleString("pt-BR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatSigned(
  value: number | null | undefined,
  digits = 2
): string {
  if (!isFiniteNumber(value)) return "—";
  const prefix = value > 0 ? "+" : "";
  return `${prefix}${formatNumber(value, digits)}`;
}

export function formatReais(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) return "—";
  const rounded = Math.round(value);
  return `R$ ${rounded.toLocaleString("pt-BR")}`;
}

export function formatSignedReais(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) return "—";
  const rounded = Math.round(value);
  const sign = rounded > 0 ? "+" : rounded < 0 ? "-" : "";
  return `${sign}R$ ${Math.abs(rounded).toLocaleString("pt-BR")}`;
}

export function formatCoord(value: number): string {
  return Number(value.toFixed(5)).toString().replace(".", ",");
}
