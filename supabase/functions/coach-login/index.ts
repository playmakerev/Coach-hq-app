const headers = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, apikey, content-type, x-client-info',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Cache-Control': 'no-store',
};
function reply(status: number, body: object) {
  return Response.json(body, {status, headers});
}
Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response(null, {headers});
  if (req.method !== 'POST') return reply(405, {error: 'Use POST'});
  const invalid = () => reply(401, {error:'Incorrect username or password.'});
  try {
    const {username, password} = await req.json();
    if (typeof username !== 'string' || !/^[a-z0-9_-]{1,64}$/i.test(username) ||
        typeof password !== 'string' || !password || password.length > 1024) return invalid();
    const url = Deno.env.get('SUPABASE_URL')!;
    const admin = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
    const lookup = await fetch(url+'/rest/v1/rpc/coach_hq_login_address', {
      method:'POST', headers:{apikey:admin, Authorization:'Bearer '+admin,'Content-Type':'application/json'},
      body:JSON.stringify({login_name:username.toLowerCase()}),
    });
    if (!lookup.ok) return reply(503,{error:'Sign-in temporarily unavailable.'});
    const email = await lookup.json();
    const auth = await fetch(url+'/auth/v1/token?grant_type=password',{
      method:'POST', headers:{apikey:Deno.env.get('SUPABASE_ANON_KEY')!,'Content-Type':'application/json'},
      body:JSON.stringify({email:email || 'unassigned-coach@invalid.invalid',password}),
    });
    if (auth.status===429) return reply(429,{error:'Too many attempts. Please try again later.'});
    if (!email || !auth.ok) return invalid();
    const {access_token,refresh_token} = await auth.json();
    return reply(200,{access_token,refresh_token});
  } catch {
    return reply(400,{error:'Unable to process sign-in.'});
  }
});
