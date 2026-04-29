# Asistente RAG — Ventanas de Aluminio

## Requisitos previos
- Python 3.11+
- Node.js 18+
- Cuenta en [Supabase](https://supabase.com) (plan gratuito vale para empezar)
- API Key de [OpenAI](https://platform.openai.com)

---

## 1. Supabase — configurar base de datos

1. Crear proyecto nuevo en supabase.com
2. Ir a **SQL Editor** y ejecutar todo el contenido de `supabase/schema.sql`
3. Ir a **Storage → Buckets** → crear bucket llamado `documents` (privado)
4. Copiar:
   - Project URL → `SUPABASE_URL`
   - service_role key (en Settings → API) → `SUPABASE_KEY`

---

## 2. Backend

```bash
cd backend

# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus claves reales

# Arrancar servidor
uvicorn main:app --reload --port 8000
```

El backend queda en http://localhost:8000
Documentación automática: http://localhost:8000/docs

---

## 3. Frontend

```bash
cd frontend

npm install
npm run dev
```

La app queda en http://localhost:5173

---

## 4. Primer acceso

Usuario administrador creado por el schema SQL:
- **Email:** admin@empresa.com
- **Contraseña:** admin1234

**Cambiar la contraseña en producción.**

Para generar el hash de una nueva contraseña:
```python
from passlib.context import CryptContext
ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
print(ctx.hash("tu-nueva-contraseña"))
```
Luego actualizar en Supabase: `update users set password_hash = '...' where email = 'admin@empresa.com';`

---

## 5. Subir los PDFs

1. Entrar con el usuario admin
2. Ir a **Documentos**
3. Subir `CATALOGO GENERAL ALUMINO 0423w_PROCOMSA.pdf` con título "Catálogo Herrajes PROCOMSA"
4. Subir `COR-VISION.pdf` con título "Sistema COR VISION — Cortizo"
5. Esperar a que el estado cambie a **Listo** (puede tardar 2-5 min por PDF)

---

## Estructura del proyecto

```
backend/
  main.py              # Entrada FastAPI
  config.py            # Variables de entorno
  routers/
    auth.py            # Login / me
    documents.py       # Subir / listar / borrar PDFs
    chat.py            # Preguntas y historial
  services/
    pdf_processor.py   # Extraer texto y chunks de PDFs
    embeddings.py      # OpenAI embeddings
    rag.py             # Búsqueda semántica + respuesta IA
  db/
    supabase_client.py # Cliente Supabase singleton

frontend/
  src/
    pages/
      Login.jsx        # Pantalla de login
      Chat.jsx         # Chat principal
      Documents.jsx    # Gestión de documentos (solo admin)
    components/
      Layout.jsx       # Sidebar + navegación
    api/
      client.js        # Llamadas al backend

supabase/
  schema.sql           # Tablas, índices, función RPC match_chunks
```
