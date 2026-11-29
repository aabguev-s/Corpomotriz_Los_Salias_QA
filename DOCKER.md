# Ejecución con Docker

Requisitos: Docker Engine y Docker Compose.

Desde la raíz del proyecto, inicia MySQL, el backend Spring Boot y el frontend Angular:

```bash
docker compose up --build
```

- Aplicación: <http://localhost:4200>
- API del backend: <http://localhost:8080>
- MySQL: `localhost:3306` (usuario `root`)
- Grafana (Métricas QA): <http://localhost:3000> (usuario `admin` / contraseña `admin` — ver [GRAFANA.md](./GRAFANA.md))

La primera inicialización crea `repuestos_db` e importa el esquema de `database/init/001_schema.sql`. Los datos de MySQL persisten en el volumen `mysql_data`; el script de inicialización no vuelve a ejecutarse sobre una base ya creada.

Para cambiar la contraseña de desarrollo de MySQL, define `MYSQL_ROOT_PASSWORD` antes de iniciar Compose. También puedes cambiar los puertos publicados con `FRONTEND_PORT`, `BACKEND_PORT` y `MYSQL_PORT`.

Para detener los servicios conserva los datos con `docker compose down`. **Para borrar también la base de datos y su volumen** (acción irreversible), ejecuta `docker compose down -v`.
