-- Ejecutar en el SQL Editor de Supabase
-- 1. Habilitar extensión pgvector
create extension if not exists vector;

-- 2. Tabla de usuarios internos
create table if not exists users (
  id          uuid primary key default gen_random_uuid(),
  email       text unique not null,
  name        text not null,
  password_hash text not null,
  role        text not null default 'user' check (role in ('admin', 'user')),
  created_at  timestamptz default now()
);

-- 3. Tabla de documentos
create table if not exists documents (
  id           uuid primary key default gen_random_uuid(),
  title        text not null,
  file_name    text not null,
  file_type    text not null default 'pdf',
  storage_path text,
  status       text not null default 'pending',
  chunk_count  int default 0,
  created_by   uuid references users(id) on delete set null,
  uploaded_at  timestamptz default now()
);

-- 4. Tabla de chunks con embedding
create table if not exists document_chunks (
  id           uuid primary key default gen_random_uuid(),
  document_id  uuid not null references documents(id) on delete cascade,
  chunk_text   text not null,
  chunk_index  int not null,
  page_num     int,
  embedding    vector(1536),   -- text-embedding-3-small = 1536 dimensiones
  created_at   timestamptz default now()
);

-- Índice para búsqueda vectorial rápida (cosine distance)
create index if not exists idx_chunks_embedding
  on document_chunks using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);

-- 5. Tabla de historial de chat
create table if not exists chat_history (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid references users(id) on delete cascade,
  question   text not null,
  answer     text not null,
  sources    jsonb default '[]',
  created_at timestamptz default now()
);

-- 6. Función RPC para búsqueda semántica (usada por el backend)
create or replace function match_chunks(
  query_embedding    vector(1536),
  match_threshold    float,
  match_count        int,
  filter_document_id uuid default null
)
returns table (
  id             uuid,
  document_id    uuid,
  document_title text,
  file_name      text,
  chunk_text     text,
  page_num       int,
  similarity     float
)
language sql stable
as $$
  select
    dc.id,
    dc.document_id,
    d.title  as document_title,
    d.file_name,
    dc.chunk_text,
    dc.page_num,
    1 - (dc.embedding <=> query_embedding) as similarity
  from document_chunks dc
  join documents d on d.id = dc.document_id
  where
    d.status = 'ready'
    and (filter_document_id is null or dc.document_id = filter_document_id)
    and 1 - (dc.embedding <=> query_embedding) >= match_threshold
  order by dc.embedding <=> query_embedding
  limit match_count;
$$;

-- 7. Row Level Security — los documentos no son públicos
alter table documents      enable row level security;
alter table document_chunks enable row level security;
alter table chat_history    enable row level security;
alter table users           enable row level security;

-- El backend usa service_role key → bypasa RLS automáticamente.
-- Estas políticas bloquean acceso directo desde el frontend o externos.
create policy "backend only" on documents      using (false);
create policy "backend only" on document_chunks using (false);
create policy "backend only" on chat_history    using (false);
create policy "backend only" on users           using (false);

-- 8. Bucket de Storage (ejecutar desde Supabase Dashboard o con service_role)
-- insert into storage.buckets (id, name, public) values ('documents', 'documents', false);

-- 9. Usuario administrador inicial (cambiar contraseña en producción)
-- La contraseña es: admin1234  (bcrypt hash generado con passlib)
insert into users (email, name, password_hash, role) values
  ('admin@empresa.com', 'Administrador', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj0oiNZ2bSdm', 'admin')
on conflict (email) do nothing;
