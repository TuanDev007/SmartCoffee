import { api } from '../shared/api.js';
import { escapeHtml, formatVnd, openModal, renderState, showToast } from '../shared/ui.js';

const base = '/management/';
const positions = { barista:'Pha chế', waiter:'Phục vụ', cashier:'Thu ngân' };
const text = value => escapeHtml(String(value ?? ''));
const today = () => new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date());
function plusDays(day, delta) {
  const date = new Date(`${day}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + delta);
  return date.toISOString().slice(0,10);
}
function input(label,name,value='',type='text',attrs='') {
  return `<label>${label}<input name="${name}" type="${type}" value="${text(value)}" ${attrs}></label>`;
}
function select(label,name,options,selected) {
  return `<label>${label}<select name="${name}" required>${options.map(([value,label])=>
    `<option value="${text(value)}" ${String(selected)===String(value)?'selected':''}>${text(label)}</option>`).join('')}</select></label>`;
}
function editDialog(title,fields,submitLabel,save,reload) {
  openModal({title,bodyHtml:`<form class="stack">${fields}<p role="alert" class="field-error"></p><button type="submit" class="btn-primary">${submitLabel}</button></form>`,
    onMount(body,close) {
      const form=body.querySelector('form');
      const status=form.elements.employed;
      if(status) {
        const sync=()=>{form.elements.ended_on.closest('label').hidden=status.value==='1';form.elements.ended_on.required=status.value==='0';};
        status.onchange=sync;sync();
      }
      form.onsubmit=async event=>{
        event.preventDefault();
        const button=form.querySelector('[type=submit]');
        if(button.disabled)return;
        button.disabled=true;
        try {
          const result = await save(Object.fromEntries(new FormData(form)));
          if (!result?.id && result?.removed !== true) throw new Error('Chưa nhận được xác nhận. Tải lại danh sách để kiểm tra trước khi gửi lại.');
          showToast('Đã lưu thay đổi.');
          if(form.isConnected)close();
          await reload();
        } catch(err) {
          form.querySelector('[role=alert]').textContent=Object.values(err.fields||{}).join(' ')||err.message;
        } finally {button.disabled=false;}
      };
    }});
}
function employeeForm(person,rate,reload) {
  const history = person.rates?.length ? `<details><summary>Lịch sử đơn giá</summary><ul>${person.rates.map(r =>
    `<li>${text(r.effective_on)} · ${formatVnd(r.hourly_rate)}/giờ</li>`).join('')}</ul></details>` : '';
  const fields=history+input('Họ tên','full_name',person.full_name,'text','required maxlength="120"')+
    select('Vị trí','position',Object.entries(positions),person.position)+input('Số điện thoại','phone',person.phone,'tel','maxlength="32"')+
    input('Đơn giá mỗi giờ (đồng)','hourly_rate',rate,'number','required min="0" step="1"')+
    input('CCCD','identity_no',person.identity_no,'text','pattern="[0-9]{12}"')+input('Địa chỉ','address',person.address)+
    input('Ngân hàng','bank',person.bank)+input('Số tài khoản','bank_account',person.bank_account,'text','pattern="[0-9]+"')+
    (person.id ? select('Trạng thái','employed',[[1,'Đang làm'],[0,'Đã nghỉ']],person.employed)+input('Ngày làm cuối','ended_on',person.ended_on,'date'):'');
  editDialog(person.id?'Hồ sơ nhân viên':'Thêm nhân viên',fields,'Lưu hồ sơ',values=>{
    values.hourly_rate=Number(values.hourly_rate);
    if(person.id) {
      values.employed=values.employed==='1';
      return api.patch(base+'employees/'+person.id,values);
    }
    return api.post(base+'employees',values);
  },reload);
}
export async function mountEmployees(panel) {
  renderState(panel,{type:'loading',message:'Đang tải hồ sơ…'});
  try {
    const rows=await api.get(base+'employees');
    const code = id => 'NV'+String(id).padStart(2,'0');
    rows.sort((a,b)=>a.id-b.id);
    panel.innerHTML=`<section class="card stack people-panel"><div class="row-between"><div><h2>Nhân sự</h2>
      <span class="muted">${rows.length} nhân viên · ${rows.filter(r=>r.employed).length} đang làm</span></div>
      <button class="btn-primary" data-new>+ Thêm nhân viên</button></div>
      <label class="stack employee-filter">Lọc theo ID<input type="search" placeholder="vd NV07"></label>
      <div class="employee-grid">${rows.map(r=>`<button class="employee-card" type="button" data-person="${r.id}" data-code="${code(r.id)}">
        <span class="employee-head"><span class="employee-avatar" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></span>
        <span class="employee-status">${r.employed?'Đang làm':'Đã nghỉ'}</span></span>
        <strong>${text(r.full_name)}</strong><span class="muted">${code(r.id)} · ${positions[r.position]}</span>
        <span>${text(r.phone)||'Chưa có số điện thoại'}</span><span class="employee-rate">${formatVnd(r.hourly_rate||0)}/giờ</span></button>`).join('')}</div>
      <p class="muted" data-empty ${rows.length?'hidden':''}>${rows.length?'Không có nhân viên khớp mã.':'Chưa có hồ sơ nhân viên.'}</p></section>`;
    panel.querySelector('[type=search]').oninput = event => {
      const query = event.target.value.trim().toUpperCase();
      const cards = panel.querySelectorAll('[data-code]');
      for (const card of cards) card.hidden = !card.dataset.code.includes(query);
      panel.querySelector('[data-empty]').hidden = Boolean(panel.querySelector('[data-code]:not([hidden])'));
    };
    const reload=()=>mountEmployees(panel);
    panel.querySelector('[data-new]').onclick=()=>employeeForm({},0,reload);
    for(const button of panel.querySelectorAll('[data-person]')) button.onclick=async()=>{
      try {
        const p=await api.get(base+'employees/'+button.dataset.person);
        if(button.isConnected)employeeForm(p,rows.find(r=>r.id===p.id).hourly_rate,reload);
      }catch(e){showToast(e.message,'error');}
    };
  } catch(e){renderState(panel,{type:'error',message:e.message,actionLabel:'Thử lại',onAction:()=>mountEmployees(panel)});}
}
export async function mountSchedule(panel,date=today()) {
  renderState(panel,{type:'loading',message:'Đang tải lịch ca…'});
  try {
    const [week,people]=await Promise.all([api.get(base+'schedule?date='+date),api.get(base+'employees')]);
    const days=Array.from({length:7},(_,i)=>plusDays(week.monday,i));
    const reload=()=>mountSchedule(panel,date);
    const active=people.filter(p=>p.employed);
    panel.innerHTML=`<section class="card stack"><div class="row-between"><h2 class="card-title">Lịch làm việc theo tuần</h2>
      <div class="row"><button data-check>Kiểm tra lịch</button></div></div>
      <div class="row schedule-controls"><button data-prev aria-label="Tuần trước">← Tuần trước</button><button data-today>Tuần này</button>${input('Tuần chứa ngày','week',date,'date')}
      <button data-next aria-label="Tuần sau">Tuần sau →</button></div><div data-report aria-live="polite"></div>
      ${!week.templates.length?'<p>Vào Cài đặt để thêm ca mẫu đầu tiên.</p>':''}
      ${week.templates.length ? `<div class="table-wrap schedule-week" tabindex="0" aria-label="Lịch tuần, cuộn ngang để xem các ngày"><table class="data-table"><thead><tr><th scope="col">Ca</th>
        ${days.map(day=>`<th scope="col">${new Intl.DateTimeFormat('vi-VN',{weekday:'short',day:'2-digit',month:'2-digit',timeZone:'UTC'}).format(new Date(day))}</th>`).join('')}</tr></thead>
        <tbody>${week.templates.map(t=>`<tr><th scope="row">${text(t.name)}<small>${t.starts.slice(0,5)} – ${t.ends.slice(0,5)}${t.ends<t.starts?' (hôm sau)':''}</small></th>
        ${days.map(day=>`<td><div class="stack">${week.assignments.filter(a=>a.work_date===day&&a.template_id===t.id).map(a=>
          `<div><span>${text(a.full_name)} · ${positions[a.position]}</span><button data-remove="${a.id}" aria-label="Bỏ ca của ${text(a.full_name)}">Bỏ ca</button></div>`).join('')}
          <button data-date="${day}" data-template-id="${t.id}" ${active.length?'':'disabled'}>+ Phân ca</button></div></td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}</section>`;
    panel.querySelector('[name=week]').onchange=e=>{if(e.target.value)mountSchedule(panel,e.target.value);};
    panel.querySelector('[data-today]').onclick=()=>mountSchedule(panel,today());
    panel.querySelector('[data-prev]').onclick=()=>mountSchedule(panel,plusDays(date,-7));
    panel.querySelector('[data-next]').onclick=()=>mountSchedule(panel,plusDays(date,7));
    for(const btn of panel.querySelectorAll('[data-template-id]'))btn.onclick=()=>{
      const {date:day,templateId}=btn.dataset;
      const template=week.templates.find(t=>t.id===Number(templateId));
      editDialog(`${template.name} · ${day}`,select('Nhân viên','employee_id',active.map(p=>[p.id,p.full_name+' · '+positions[p.position]])),
        'Lưu phân ca',v=>api.post(base+'assignments',{work_date:day,template_id:template.id,employee_id:Number(v.employee_id)}),reload);
    };
    for(const btn of panel.querySelectorAll('[data-remove]'))btn.onclick=()=>{
      const a=week.assignments.find(a=>a.id===Number(btn.dataset.remove));
      editDialog('Bỏ phân ca',`<p>${text(a.full_name)} · ${text(week.templates.find(t=>t.id===a.template_id).name)} · ${a.work_date}</p>`,
        'Xác nhận bỏ ca',()=>api.del(base+'assignments/'+a.id),reload);
    };
    panel.querySelector('[data-check]').onclick=async event=>{
      const button=event.currentTarget, out=panel.querySelector('[data-report]');
      button.disabled=true;out.textContent='Đang kiểm tra…';
      try {
        const report=await api.get(base+'schedule/review?date='+date);
        out.innerHTML=`<h3>Kết quả kiểm tra tuần</h3><p>Lương ước tính theo lịch: ${formatVnd(report.estimated_wages)}</p><details><summary>${report.warnings.length} cảnh báo</summary>
        <ul>${report.warnings.map(msg=>`<li>${text(msg)}</li>`).join('')}</ul></details>`;
      }catch(e){out.textContent=e.message;}finally{button.disabled=false;}
    };
  }catch(e){renderState(panel,{type:'error',message:e.message,actionLabel:'Thử lại',onAction:()=>mountSchedule(panel,date)});}
}

export async function mountTemplateSettings(panel) {
  const reload = () => mountTemplateSettings(panel);
  renderState(panel,{type:'loading',message:'Đang tải ca mẫu…'});
  try {
    const {templates} = await api.get(base+'schedule?date='+today());
    panel.innerHTML = `<section class="card stack"><div class="row-between"><h2>Ca mẫu</h2><button data-template>Thêm ca mẫu</button></div>
      ${templates.map(t => `<article class="stack"><strong>${text(t.name)}</strong><span>${text(t.starts.slice(0,5))} – ${text(t.ends.slice(0,5))}${t.ends<t.starts?' (hôm sau)':''}</span>
      <span>${Object.entries(positions).map(([role,label])=>label+' '+Number(t[role])).join(' · ')}</span></article>`).join('') || '<p>Chưa có ca mẫu.</p>'}</section>`;
    panel.querySelector('[data-template]').onclick=()=>{
      const fields=input('Tên ca','name','','text','required')+input('Bắt đầu','starts','','time','required')+input('Kết thúc','ends','','time','required')+
        Object.entries(positions).map(([role,label])=>input('Số người cần · '+label,role,0,'number','required min="0" max="999"')).join('');
      editDialog('Thêm ca mẫu',fields,'Lưu ca mẫu',v=>{
        for(const role of Object.keys(positions)) v[role]=Number(v[role]);
        return api.post(base+'templates',v);
      },reload);
    };
  } catch (error) {
    renderState(panel,{type:'error',message:error.message,actionLabel:'Thử lại',onAction:reload});
  }
}
