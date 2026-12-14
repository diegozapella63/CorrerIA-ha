#!/bin/bash
# CorrerIA 1.122.0: o neko do Chrome virtual. Com a placa da Intel, espera o VAAPI responder (logo depois de ligar ele às
# vezes ainda não responde) e apaga o registro velho do GStreamer, para o neko achar o codificador da placa (vah264enc).
if [[ -n "${CORRERIA_VAAPI:-}" ]]; then
  for _ in $(seq 1 20); do
    vainfo --display drm --device "$CORRERIA_VAAPI" >/dev/null 2>&1 && break
    sleep 0.5
  done
  rm -rf "$HOME/.cache/gstreamer-1.0"
fi
exec /usr/bin/neko serve --server.static /var/www
