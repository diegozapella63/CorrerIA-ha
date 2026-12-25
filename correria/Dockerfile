# CorrerIA: imagem do app do Home Assistant (fora do amd64; no amd64, o Dockerfile.amd64, com o Chrome virtual).
# Só Python e a biblioteca padrão; nenhum pacote extra. As fontes vêm junto, em app/www/fonts.
FROM python:3.12-alpine

RUN apk add --no-cache tzdata

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY app/ /app/
# a versão fica só no config.yaml: o servidor lê daqui (e a tela recebe pelo /api/estado)
COPY config.yaml /app/config.yaml
# as novidades da versão, no Sobre (novidades.py)
COPY CHANGELOG.md /app/CHANGELOG.md

CMD ["python3", "/app/server.py"]
