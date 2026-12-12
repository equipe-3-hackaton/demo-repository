-- Le service Storage existe uniquement sur Supabase.
do $$
begin
  if to_regclass('storage.buckets') is not null then
    insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
    values ('story-assets','story-assets',false,12000000,array['image/png'])
    on conflict(id) do nothing;
  end if;
end $$;
