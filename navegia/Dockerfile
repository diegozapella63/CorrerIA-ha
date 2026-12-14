# NavegIA: o Chrome do neko (github.com/m1k1o/neko, Apache-2.0) na imagem com a codificação de vídeo da Intel (VAAPI),
# atrás do ingress do Home Assistant. Sem a placa da Intel, o neko codifica pelo processador (a mesma imagem).
# Só amd64 (as imagens da Intel do neko são só amd64).
FROM ghcr.io/m1k1o/neko/intel-google-chrome:3.2.0

# o neko só na própria máquina (o porteiro, na porta do ingress, é quem fala com ele); o driver novo da Intel (iHD)
ENV NEKO_SERVER_BIND=127.0.0.1:48080 \
    LIBVA_DRIVER_NAME=iHD \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY rootfs/ /
# o grupo da placa entra antes de tudo ligar (no navegia-iniciar), não pelo supervisord (corria junto com o neko)
RUN set -eux; \
    chmod 755 /usr/local/bin/navegia-iniciar /usr/local/bin/navegia-neko; \
    rm -f /etc/neko/supervisord/supervisord.rendergroup.conf; \
    python3 -c "import json, urllib.request"

CMD ["/usr/local/bin/navegia-iniciar"]
