import {createClient} from "npm:@supabase/supabase-js@2.119.2";
const origin="https://coach-hq-practice-app.vercel.app";
const headers={"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Headers":"apikey, authorization, content-type, x-client-info","Access-Control-Allow-Methods":"POST, OPTIONS","Cache-Control":"no-store"};
const send=(body:object,status=200)=>Response.json(body,{status,headers});
Deno.serve(async req=>{
 if(req.headers.get("origin")!==origin)return send({error:"Forbidden"},403);
 if(req.method==="OPTIONS")return new Response(null,{headers});
 if(req.method!=="POST")return send({error:"Use POST"},405);
 try{
  if(Number(req.headers.get("content-length")||0)>1024)return send({error:"Invalid code"},400);
  const body=await req.text();if(body.length>1024)return send({error:"Invalid code"},400);
  const {code}=JSON.parse(body);
  if(typeof code!=="string"||!/^[a-f0-9]{64}$/.test(code))return send({error:"Invalid or expired pairing link"},401);
  const admin=createClient(Deno.env.get("SUPABASE_URL")!,Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!,{auth:{persistSession:false,autoRefreshToken:false}});
  const {data:email,error}=await admin.rpc("coach_hq_redeem_pair",{p_code:code});
  if(error)return send({error:"Pairing unavailable"},503);
  if(typeof email!=="string"||!email)return send({error:"Invalid or expired pairing link"},401);
  const {data,error:linkError}=await admin.auth.admin.generateLink({type:"magiclink",email});
  if(linkError||!data.properties?.hashed_token)return send({error:"Link could not be exchanged. Request a new pairing link."},503);
  return send({token_hash:data.properties.hashed_token});
 }catch{return send({error:"Unable to process pairing link"},400)}
});