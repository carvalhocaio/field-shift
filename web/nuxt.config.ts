import tailwindcss from "@tailwindcss/vite";

const apiTarget = process.env.SWATH_API_URL || "http://127.0.0.1:8765";

export default defineNuxtConfig({
  compatibilityDate: "latest",
  ssr: false,
  devtools: { enabled: false },
  modules: ["@nuxtjs/color-mode"],
  colorMode: {
    classSuffix: "",
    preference: "light",
    fallback: "light",
    storageKey: "swath-theme",
  },
  css: ["~/assets/css/main.css"],
  vite: {
    plugins: [tailwindcss() as never],
    server: {
      proxy: {
        "/api": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/health": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/ready": {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
  },
  devServer: {
    port: 3000,
  },
  app: {
    head: {
      htmlAttrs: { lang: "pt-BR" },
      title: "Swath — Rotação de culturas com dados da NASA",
      meta: [
        {
          name: "description",
          content:
            "Compara rotações de culturas para o seu talhão usando clima, vegetação, umidade do solo e água subterrânea da NASA, com custos da CONAB e IBGE.",
        },
        { name: "theme-color", content: "#f7f5ef" },
        {
          property: "og:title",
          content: "Swath — Rotação de culturas com dados da NASA",
        },
        {
          property: "og:description",
          content:
            "Compara rotações de culturas para o seu talhão usando clima, vegetação, umidade do solo e água subterrânea da NASA, com custos da CONAB e IBGE.",
        },
        { property: "og:type", content: "website" },
        { property: "og:locale", content: "pt_BR" },
      ],
      link: [
        { rel: "icon", type: "image/svg+xml", href: "/favicon.svg" },
        { rel: "preconnect", href: "https://fonts.googleapis.com" },
        {
          rel: "preconnect",
          href: "https://fonts.gstatic.com",
          crossorigin: "",
        },
        {
          rel: "stylesheet",
          href: "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap",
          media: "print",
          onload: "this.media='all'",
        },
      ],
      noscript: [
        {
          innerHTML:
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap">',
        },
      ],
    },
  },
});
