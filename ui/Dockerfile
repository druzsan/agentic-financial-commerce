# Build the user interface, then serve the static files.
FROM node:24-alpine AS build
RUN npm install --global pnpm@12.20.0
WORKDIR /ui
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm run build

FROM nginx:1.29-alpine
COPY --from=build /ui/dist /usr/share/nginx/html
EXPOSE 80
