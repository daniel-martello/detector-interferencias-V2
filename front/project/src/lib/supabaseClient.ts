import { createClient } from "@supabase/supabase-js";

const supabaseUrl =
  import.meta.env.VITE_SUPABASE_URL ?? import.meta.env.SUPABASE_URL;
const supabaseAnonKey =
  import.meta.env.VITE_SUPABASE_ANON_KEY ?? import.meta.env.SUPABASE_ANON_KEY;

if (!supabaseUrl) {
  throw new Error("Missing Supabase URL environment variable");
}

if (!supabaseAnonKey) {
  throw new Error("Missing Supabase anon key environment variable");
}

export const supabase = createClient(supabaseUrl, supabaseAnonKey);
