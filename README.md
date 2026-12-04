# FlexStep – Shoe E-Commerce (Step Ahead)

## Status
Phase 1: backend foundation (18 tables, JWT auth, roles, admin seeding).
Phase 2: categories, brands, products (filters, search, sort, pagination), image upload.
Next: cart, wishlist, coupons, orders/inventory, then React frontend.

## Database setup (MySQL)
```sql
CREATE DATABASE flexstep CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## Run the backend
```bash
cp .env.example .env        # edit DATABASE_URL, JWT_SECRET, ADMIN_*
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Tables are created and the admin user is seeded on first start.
API docs: http://localhost:8000/docs

## Auth endpoints
- POST /api/auth/register
- POST /api/auth/login (form: username=email, password)
- GET  /api/auth/me

## Catalog endpoints
Public: GET /api/categories, /api/brands, /api/products (q, category, brand_id, min_price, max_price, size, color, featured, sort=latest|price_asc|price_desc|popular, page, page_size), /api/products/{slug}
Admin (Bearer token, role=admin): POST/PUT/DELETE /api/admin/categories|brands|products,
GET /api/admin/products (includes inactive), POST /api/admin/products/{id}/images (multipart `files`), DELETE /api/admin/products/{id}/images/{image_id}
Images go to Cloudinary when CLOUDINARY_URL is set, otherwise to backend/uploads/ (served at /uploads).

## Shop endpoints (Phase 3)
Customer: /api/cart (+/items), /api/wishlist, /api/coupons/validate, POST /api/orders (COD live; JazzCash/Easypaisa/card return 501 until merchant keys exist), GET /api/orders, POST /api/orders/{id}/cancel, /api/notifications, /api/banners
Admin: /api/admin/orders, PUT /api/admin/orders/{id}/status, /api/admin/coupons, /api/admin/stats, /api/admin/banners, /api/admin/notifications
Stock is reserved atomically when an order is placed and restored on cancellation.

## Run the storefront (Phase 4)
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxies /api and /uploads to the backend on :8000)
npm run build    # production build in frontend/dist
```
Pages: home, shop (filters/sort/pagination), product detail, cart, checkout (COD), login/register, account + orders, wishlist.

## Admin dashboard (Phase 5)
Log in with ADMIN_EMAIL / ADMIN_PASSWORD from .env, then open http://localhost:5173/admin (an Admin link also appears in the store header).
Sections: dashboard stats + 30-day sales chart + low stock, products (create/edit/delete, sizes & stock, colors, images), orders (status workflow + tracking), categories & brands, coupons & banners, customers.
Change the seeded admin password before going live.

## Accounts (Phase 6)
Reviews (verified buyers only, admin-approved), forgot/reset password, saved addresses, profile + change password.
Password reset emails use SMTP_* in .env. With SMTP_HOST empty, the reset link is printed in the backend console (development).

## Launch (Phase 7)
**Notifications:** order confirmation emails (SMTP_* in .env) and WhatsApp alerts to the store (WHATSAPP_* via Meta Cloud API; Meta may require an approved template for messages outside a 24-hour chat window). Unconfigured channels log to the backend console. STORE_WHATSAPP adds a chat button to the storefront.
**Analytics:** admin dashboard has daily / weekly / monthly sales and top products.
**Production with Docker:**
```bash
cp .env.example .env     # set ENV=production, JWT_SECRET (32+ random chars), ADMIN_PASSWORD, DB_PASSWORD, DB_ROOT_PASSWORD, FRONTEND_URL, SMTP_*, CLOUDINARY_URL
docker compose up -d --build
```
The backend refuses to start in production with default secrets. API docs are disabled in production. Put HTTPS in front (Cloudflare, Caddy or certbot) before taking real orders.
**Backups:** `scripts/backup.sh` (cron daily). Restore: `gunzip < backups/FILE.sql.gz | docker compose exec -T db mysql -uroot -p<ROOT_PASSWORD> flexstep`. Without Cloudinary, also back up the `uploads` Docker volume.
**Errors:** backend errors go to app_errors.log and container logs. Login, register and password-reset are rate-limited.
