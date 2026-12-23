export interface CropOption {
  id: string;
  nome: string;
}

export interface DemoField {
  nome: string;
  contorno: [number, number][];
  rotacao: RotationSelection;
  prioridades: Partial<Priorities>;
  excluidas: string[];
}

export interface ByokProviderMeta {
  id: string;
  label: string;
  default_model: string;
  models: string[];
  key_placeholder: string;
}

export interface AppConfig {
  version: string;
  conversa: boolean;
  earthdata: boolean;
  culturas: {
    verao: CropOption[];
    safrinha: CropOption[];
    entressafra: CropOption[];
  };
  demo_field: DemoField;
  byok_providers?: ByokProviderMeta[];
}

export interface MunicipalityItem {
  id: string;
  nome: string;
  uf: string;
  latitude: number;
  longitude: number;
}

export interface BoundarySummary {
  area_ha: number;
  centroid: [number, number];
  pixels: number;
  pixel_centers: [number, number][];
  warnings: string[];
  geojson: string;
  message: string;
}

export interface RotationSelection {
  verao: string | null;
  safrinha: string | null;
  entressafra: string | null;
}

export interface Priorities {
  agua: number;
  solo: number;
  nitrogenio: number;
  pragas: number;
  renda: number;
  forragem: number;
}

export interface FarmerPricePayload {
  crop: string;
  price_r: number;
  unit: string;
}

export interface SoilTestPayload {
  clay_pct?: number | null;
  organic_matter_pct?: number | null;
  ph?: number | null;
  base_saturation_pct?: number | null;
  p_mg_dm3?: number | null;
  k_mg_dm3?: number | null;
}

export interface NematodePayload {
  species: string;
  roots_per_10g?: number | null;
  soil_per_200cm3?: number | null;
}

export interface FieldFormPayload {
  nome: string;
  contorno?: [number, number][];
  latitude?: number | null;
  longitude?: number | null;
  rotacao: RotationSelection;
  prioridades: Priorities;
  gado: boolean;
  excluidas: string[];
  precos: FarmerPricePayload[];
  analise_solo?: SoilTestPayload;
  nematoides: NematodePayload[];
  observacoes: string;
}

export interface ClimateMonth {
  month: number;
  rain_mm: number;
  et0_mm: number;
  water_balance_mm: number;
}

export interface ClimateSummary {
  latitude: number;
  longitude: number;
  first_year: number;
  last_year: number;
  rain_source: string;
  annual_rain_mm: number;
  power_annual_rain_mm?: number | null;
  longest_wet_season_dry_spell_days: number;
  months: ClimateMonth[];
  inicio_das_chuvas?: {
    media: string;
    anos: number;
    deslocamento_dias: number;
    media_primeira_metade: string;
    media_segunda_metade: string;
  } | null;
}

export interface VegetationSummary {
  first_date: string;
  last_date: string;
  observations: number;
  monthly_ndvi: Record<string, number>;
  low_cover_months: number[];
  peak_month: number;
  pixels: number;
  pixels_not_cropland: number;
  area_ha?: number | null;
}

export interface FieldPatches {
  source: string;
  field_ndvi: number;
  weak_pixels: number;
  weak_ha: number;
  weak_share: number;
  weak_ndvi?: number | null;
  weak_where?: string | null;
}

export interface SoilWater {
  source: string;
  first_year: number;
  last_year: number;
  wilting_point_m3_m3: number;
  readily_available_mm: Record<string, number>;
  driest_year_mm: Record<string, number>;
}

export interface GroundwaterTrend {
  source: string;
  first_year?: number;
  last_year?: number;
  trend_mm_per_year?: number | null;
  change_mm?: number | null;
  direction?: string | null;
  seasonal_range_mm?: number | null;
  lowest_year?: number | null;
}

export interface CropWaterSummary {
  crop: string;
  soil_carryover_mm?: number | null;
  soil_carryover_driest_year_mm?: number | null;
}

export interface RotationAssessment {
  system: RotationSelection;
  label: string;
  is_current: boolean;
  total: number;
  scores: Record<string, number>;
  viability: number;
  covered_months: number[];
  bare_months: number[];
  water?: CropWaterSummary[];
  evidence: string[];
  risks: string[];
  versus_current?: Record<string, number> | null;
  margin_r_ha?: number | null;
  margin_versus_current_r_ha?: number | null;
}

export interface TwoYearAssessment {
  years: RotationSelection[];
  label: string;
  total: number;
  scores: Record<string, number>;
  viability: number;
  year_totals: number[];
  evidence: string[];
  risks: string[];
  versus_current?: Record<string, number> | null;
  versus_best_one_year: number;
  margin_r_ha?: number | null;
  margin_versus_current_r_ha?: number | null;
}

export interface CropEconomics {
  crop: string;
  name: string;
  margin_r_ha: number;
  price_source?: string;
  cost_source?: string;
}

export interface Comparison {
  current: RotationAssessment;
  alternatives: RotationAssessment[];
  two_year_plans: TwoYearAssessment[];
  candidates_evaluated: number;
  regional_rules: string[];
  common_risks: string[];
  data_gaps: string[];
  economics: CropEconomics[];
}

export interface AnalysisPayload {
  perfil: {
    field_name: string;
    latitude: number;
    longitude: number;
    coordinates_source: string;
    boundary?: [number, number][] | null;
    priorities: Priorities;
  };
  clima: ClimateSummary;
  vegetacao: VegetationSummary;
  manchas?: FieldPatches | null;
  solo?: SoilWater | null;
  agua_subterranea?: GroundwaterTrend | null;
  comparacao: Comparison;
  aviso_calendario?: string | null;
}

export type RelatorioStreamEvent =
  | { etapa: string }
  | { relatorio: string; analise: AnalysisPayload }
  | { erro: string };

export type ConversaStreamEvent =
  | { etapa: string }
  | { resposta: string; sessao: string }
  | { erro: string };

export interface ReferenceProduct {
  source: string;
  measures: string;
  role: string;
}

export interface CropRefEntry {
  source: string;
  where: string;
  stance: "apoia" | "diverge" | string;
  note: string;
}

export interface ReferenceCrop {
  id: string;
  name: string;
  slots: string[];
  values: Record<string, unknown>;
  refs: Record<string, CropRefEntry[]>;
  host_caveats?: Record<string, string>;
}

export interface ReferenceDivergence {
  crop_id: string;
  crop_name: string;
  field: string;
  field_label: string;
  value: unknown;
  source: string;
  where: string;
  note: string;
}

export interface ReferenceBibliography {
  id: string;
  citation: string;
  url: string;
}

export interface ReferencesData {
  coverage: { sourced: number; total: number };
  products: ReferenceProduct[];
  rules: Record<string, number>;
  field_names: Record<string, string>;
  crops: ReferenceCrop[];
  divergences: ReferenceDivergence[];
  bibliography: ReferenceBibliography[];
}
