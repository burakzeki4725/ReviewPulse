import type { NextConfig } from "next";
const nextConfig: NextConfig = {
  // Keep the dev-mode "N" badge away from the sidebar footer (dev only; not shown in production).
  devIndicators: { position: "bottom-right" },
};
export default nextConfig;
