#!/bin/bash
# ──────────────────────────────────────────────
#  🚀 Entorno de Desarrollo Local — Odoo 18 (Inventario)
# ──────────────────────────────────────────────
# Uso:
#   ./scripts/run-dev.sh              → Inicia (primera vez: crea BD y módulo)
#   ./scripts/run-dev.sh              → Reinicia (actualiza módulo automáticamente)
#   ./scripts/run-dev.sh stop         → Para el entorno (datos preservados)
#   ./scripts/run-dev.sh reset        → Para y borra todos los datos
#   ./scripts/run-dev.sh logs         → Ver logs en tiempo real
#   ./scripts/run-dev.sh update       → Forzar actualización del módulo
# ──────────────────────────────────────────────

set -e

# Solución para Windows/Git Bash: evita que se alteren las rutas de Docker
export MSYS_NO_PATHCONV=1

ACTION="${1:-start}"

case "$ACTION" in
  start)
    echo "══════════════════════════════════════════"
    echo "  🚀 Entorno de Desarrollo — Inventario"
    echo "══════════════════════════════════════════"
    echo ""

    # El contenedor instala y actualiza el módulo en cada arranque: recrearlo basta para actualizar
    echo "🔄 Levantando servicios (la primera vez crea la BD e instala el módulo)..."
    docker compose up -d --force-recreate odoo

    echo "⏳ Esperando a que Odoo responda..."
    READY=0
    for i in $(seq 1 90); do
      if docker compose exec -T odoo python3 -c "import urllib.request as u; u.urlopen('http://localhost:8069/web/login', timeout=60)" 2>/dev/null; then
        READY=1
        break
      fi
      sleep 2
    done
    if [ "$READY" -ne 1 ]; then
      echo "❌ Odoo no responde. Revisa los logs: ./run-dev.sh logs"
      exit 1
    fi

    echo ""
    echo "  ✅ Odoo disponible en http://$(docker compose port odoo 8069 | sed 's/0.0.0.0/localhost/')  (admin / admin)"
    echo ""
    echo "  Logs:    ./run-dev.sh logs"
    echo "  Update:  ./run-dev.sh update"
    echo "  Parar:   ./run-dev.sh stop"
    echo "══════════════════════════════════════════"
    ;;
  stop)
    echo "⏹️  Parando entorno (datos preservados)..."
    docker compose down
    echo "✅ Entorno parado."
    ;;
  reset)
    echo "🗑️  Parando y borrando datos..."
    docker compose down -v --remove-orphans
    echo "✅ Entorno reseteado."
    ;;
  logs)
    docker compose logs -f odoo
    ;;
  restart)
    echo "🔄 Reiniciando Odoo..."
    docker compose restart odoo
    echo "✅ Reiniciado."
    ;;
  update)
    if [ -n "$2" ]; then
      echo "🔄 Actualizando módulo en BD '$2'..."
      docker compose run --rm -T odoo odoo -u Inventario -d "$2" --stop-after-init --no-http 2>&1 | tail -5
    fi
    echo "⚡ Reiniciando servicio (actualiza el módulo en la BD de desarrollo)..."
    docker compose restart odoo
    echo "✅ Módulo actualizado."
    ;;
  *)
    echo "Uso: $0 [start|stop|reset|logs|restart|update [nombre_db]]"
    exit 1
    ;;
esac
