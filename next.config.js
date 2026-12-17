/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  typescript: {
    tsconfigPath: './tsconfig.build.json',
  },
  eslint: {
    dirs: ['app', 'components', 'lib', 'tests'],
  },
};

export default nextConfig;
