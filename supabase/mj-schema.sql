-- 마음자람홈스쿨 · 가족 동기화 (mj_ 접두사로 함께챌린지 테이블과 완전히 분리)
create table if not exists public.mj_families (
  code text primary key,
  name text not null default '마음자람홈스쿨',
  data jsonb not null default '{}'::jsonb,
  rev bigint not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.mj_families enable row level security;
revoke all on public.mj_families from anon, authenticated;

create or replace function public.mj_get(p_code text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r public.mj_families;
begin
  select * into r from public.mj_families where code = upper(btrim(p_code));
  if not found then return jsonb_build_object('found', false); end if;
  return jsonb_build_object('found', true, 'code', r.code, 'name', r.name, 'rev', r.rev, 'updated_at', r.updated_at, 'data', r.data);
end $$;

create or replace function public.mj_rev(p_code text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r public.mj_families;
begin
  select * into r from public.mj_families where code = upper(btrim(p_code));
  if not found then return jsonb_build_object('found', false); end if;
  return jsonb_build_object('found', true, 'rev', r.rev, 'updated_at', r.updated_at);
end $$;

create or replace function public.mj_create(p_code text, p_name text, p_data jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r public.mj_families; c text := upper(btrim(p_code));
begin
  if length(c) < 6 then return jsonb_build_object('ok', false, 'error', 'code_too_short'); end if;
  insert into public.mj_families (code, name, data, rev)
  values (c, coalesce(p_name, ''), coalesce(p_data, '{}'::jsonb), 1)
  on conflict (code) do nothing returning * into r;
  if r.code is null then return jsonb_build_object('ok', false, 'error', 'code_exists'); end if;
  return jsonb_build_object('ok', true, 'code', r.code, 'rev', r.rev, 'updated_at', r.updated_at);
end $$;

create or replace function public.mj_put(p_code text, p_data jsonb, p_rev bigint, p_name text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r public.mj_families;
begin
  update public.mj_families
     set data = coalesce(p_data, data),
         name = coalesce(nullif(btrim(coalesce(p_name, '')), ''), name),
         rev = rev + 1,
         updated_at = now()
   where code = upper(btrim(p_code)) and rev = p_rev and p_data is not null
  returning * into r;
  if r.code is null then
    select * into r from public.mj_families where code = upper(btrim(p_code));
    if r.code is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
    return jsonb_build_object('ok', false, 'conflict', true, 'rev', r.rev, 'updated_at', r.updated_at, 'data', r.data);
  end if;
  return jsonb_build_object('ok', true, 'code', r.code, 'rev', r.rev, 'updated_at', r.updated_at);
end $$;

grant execute on function public.mj_get(text) to anon, authenticated;
grant execute on function public.mj_rev(text) to anon, authenticated;
grant execute on function public.mj_create(text, text, jsonb) to anon, authenticated;
grant execute on function public.mj_put(text, jsonb, bigint, text) to anon, authenticated;

notify pgrst, 'reload schema';
