FROM nginx:1.25-alpine

# Copy static frontend files
COPY src/ /usr/share/nginx/html/

# Custom nginx config for SPA + API proxy header support
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
