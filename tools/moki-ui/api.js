const prefix = location.pathname.split('/frontend/')[0];
const apiRoot = prefix ? prefix+'/backend/public' : '';
const session = fetch(apiRoot+'/api/auth/me',{credentials:'same-origin'}).then(async res=>{
  const body=await res.json();
  if(!res.ok || body.data?.user?.role!=='manager')throw Error('Cần đăng nhập bằng tài khoản quản lý.');
  return body.data.csrf_token;
});
export async function chatRequest(path, options={}) {
  const csrf=await session;
  return fetch(apiRoot+path,{...options, credentials:'same-origin', headers:{'Content-Type':'application/json','X-CSRF-Token':csrf}});
}
export async function goiApi(path,options) {
  const response=await chatRequest(path,options);
  const json=await response.json();
  if(!response.ok)throw Error(json.error?.message||'Không thể kết nối Moki.');
  return json.data;
}
