FROM docker.io/python:3.12-slim
WORKDIR /app
COPY anime-wiki-main/anime-wiki/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY anime-wiki-main/anime-wiki/ .
RUN cp -n Schema.sql schema.sql
EXPOSE 5000
ENV SECRET_KEY=cambiar-en-produccion
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
