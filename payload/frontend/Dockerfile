FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi
COPY . .
RUN test -f src/components/ui/sidebar.tsx || npm run ui:install
ARG VITE_API_URL=http://localhost:8000
ARG VITE_AUTH_MODE=legacy
ARG VITE_CLERK_PUBLISHABLE_KEY=
ARG VITE_LOCAL_PREVIEW=false
ENV VITE_API_URL=$VITE_API_URL VITE_AUTH_MODE=$VITE_AUTH_MODE VITE_CLERK_PUBLISHABLE_KEY=$VITE_CLERK_PUBLISHABLE_KEY VITE_LOCAL_PREVIEW=$VITE_LOCAL_PREVIEW
RUN npm run build
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 3000
