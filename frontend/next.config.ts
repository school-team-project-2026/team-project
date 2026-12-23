import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  ...(process.env.HOBBIX_DOCKER_BUILD === "1"
    ? { output: "standalone" as const }
    : {}),
};

export default nextConfig;
