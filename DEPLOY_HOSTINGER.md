# Despliegue de ClipsBot Studio en Hostinger KVM 4

## 1. Requisitos previos en Hostinger
- **VPS:** Plan **KVM 4** (`4 vCPU`, `16 GB RAM`, `200 GB NVMe`) con sistema operativo **Ubuntu 24.04 + Docker** (plantilla de hPanel).
- **Dominio:** Apunta el registro DNS `A` de `clips.tudominio.com` a la IP pública del VPS.
- **Firewall en hPanel:** Abrir solo puertos `22` (SSH), `80` (HTTP Let's Encrypt) y `443` (HTTPS).

## 2. Subir el código y configurar variables
```bash
git clone <TU_REPO> clipsbot && cd clipsbot
cp .env.example .env
nano .env
```
Rellena al menos:
- `DOMAIN=clips.tudominio.com` y `CLIPSBOT_PUBLIC_BASE_URL=https://clips.tudominio.com`
- `CLIPSBOT_TOKEN_SECRET` (clave aleatoria larga con `openssl rand -hex 32`)
- `ASR_BACKEND=groq` + `ASR_API_KEY` (recomendado en KVM 4 para transcribir VODs largos en segundos sin sobrecargar la CPU del VPS)
- `CLIPSBOT_LLM_PROVIDER` + `CLIPSBOT_LLM_API_KEY`
- Tus credenciales `OAUTH_*` (con redirect URI `https://clips.tudominio.com/api/oauth/callback/<provider>`) y `STRIPE_*` cuando habilites cobros reales (`CLIPSBOT_BILLING_ENFORCED=1`).

## 3. Levantar los contenedores (`caddy` + `web` + `worker`)
```bash
docker compose up -d --build
docker compose logs -f web worker
```

## 4. Primer usuario administrador
Registra tu cuenta desde la web y luego concédete rol `admin` en el VPS si quieres editar ajustes desde la UI:
```bash
docker compose exec web python -c "import saas_platform as s; c=s._connect_db(); c.execute(\"UPDATE users SET role='admin' WHERE email='tu@correo.com'\"); c.commit()"
```

## 5. Notas operativas de KVM 4
- `CONCURRENT_HEAVY_JOBS=1` + `FFMPEG_THREADS=2` protegen el VPS contra *CPU throttling* de Hostinger.
- El servicio `worker` limpia cada hora uploads incompletos (>24 h), archivos temporales (>6 h) y proyectos caducados.
- Webhook de Stripe para producción: `https://clips.tudominio.com/api/billing/webhook` (eventos: `checkout.session.completed`, `customer.subscription.deleted`).
