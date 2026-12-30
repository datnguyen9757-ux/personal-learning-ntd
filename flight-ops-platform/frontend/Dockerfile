FROM node:24 AS build
WORKDIR /w
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
FROM nginx:alpine
COPY --from=build /w/dist /usr/share/nginx/html
RUN printf 'server { listen 80; location /api/ { proxy_pass http://backend:8000; } location / { root /usr/share/nginx/html; try_files $uri /index.html; } }' > /etc/nginx/conf.d/default.conf
