import { api } from '../shared/api.js';
import { escapeHtml, openModal, renderState, showToast } from '../shared/ui.js';

const labels = {
  lech_gio_tuan:'Chênh giờ giữa nhân viên cùng vị trí (giờ/tuần)',
  gio_toi_da_ngay:'Giờ làm tối đa mỗi ngày', phut_tre_cho_phep:'Đi trễ / về sớm cho phép (phút)',
  phut_vao_som:'Vào ca sớm tối đa (phút)', gio_qua_han_ra_ca:'Quá hạn ra ca (giờ)',
  phut_mien_xac_nhan_ra:'Ra trễ được miễn xác nhận (phút)', ngay_bao_het_han_may:'Báo trước khi máy quầy hết hạn (ngày)',
  so_ngay_off_thang:'Số ngày nghỉ tối đa mỗi tháng', ngay_bao_truoc_off:'Xin nghỉ trước ít nhất (ngày)',
  phu_cap_dem:'Phụ cấp làm đêm (% đơn giá giờ)', email:'Email nhận cảnh báo',
};
const endpoint = '/management/settings';
export async function mountWorkforceSettings(panel, group) {
  renderState(panel,{type:'loading',message:'Đang tải cài đặt…'});
  try {
    const data = await api.get(endpoint);
    if (group==='counter') {
      panel.innerHTML = '<section class="card stack"><h2>Máy quầy</h2>'+ (data.devices.map(d =>
        `<article><strong>${escapeHtml(d.device_name)}</strong><p>Kích hoạt · ${escapeHtml(new Date(d.activated_at).toLocaleString('vi-VN'))}</p>
        <p>Dùng lần cuối · ${escapeHtml(new Date(d.last_used_at).toLocaleString('vi-VN'))}</p></article>`).join('') || '<p>Chưa có máy quầy.</p>')+'</section>';
      const people=(await api.get('/management/employees')).filter(person=>person.employed);
      panel.className='settings-sections';
      panel.insertAdjacentHTML('beforeend',`<section class="card stack"><h2>Màn hình quầy</h2>
        <p>${data.counter.seconds_locked>0?'Đang khóa · còn '+Math.ceil(data.counter.seconds_locked/60)+' phút':'Đang mở khóa'} · ${Number(data.counter.failed_attempts)} lần nhập sai liên tiếp</p>
        <div class="row"><button data-refresh>Làm mới</button><button data-unlock ${data.counter.seconds_locked>0?'':'disabled'}>Mở khóa màn hình quầy</button></div></section>
        <form class="card stack" data-pin><h2>Cấp PIN mới</h2><label>Nhân viên<select required name="employee"><option value="">Chọn nhân viên đang làm</option>
        ${people.map(p=>`<option value="${p.id}">${escapeHtml(p.full_name)} · NV${String(p.id).padStart(2,'0')}</option>`).join('')}</select></label>
        <button type="submit">Cấp PIN mới</button><p role="alert"></p></form>`);
      const refresh=()=>mountWorkforceSettings(panel,group);
      panel.querySelector('[data-refresh]').onclick=refresh;
      panel.querySelector('[data-unlock]').onclick=async event=>{
        const button=event.currentTarget;button.disabled=true;
        try {const result=await api.post('/management/counter/unlock',{});if(!result?.unlocked)throw Error('Chưa xác nhận mở khóa.');await refresh();}
        catch(e){button.disabled=false;showToast(e.message,'error');}
      };
      bindSubmit(panel.querySelector('[data-pin]'),async form=>{
        const employee=form.elements.employee;
        const name=employee.selectedOptions[0].textContent;
        if(!window.confirm('Cấp PIN mới cho '+name+' và thay thế PIN cũ?'))return;
        const result=await api.post('/management/employees/'+employee.value+'/pin',{});
        if(!/^\d{4}$/.test(result?.pin??''))throw Error('Chưa nhận được PIN mới.');
        form.reset();
        openModal({title:'PIN mới · '+name,bodyHtml:`<p>Giao mã này cho nhân viên trước khi đóng.</p><strong>${result.pin}</strong>`});
      });
      return;
    }
    const sections = group==='accounts' ? [['Email cảnh báo',['email']]] : [
      ['Ngưỡng lịch & chấm công',Object.keys(labels).filter(k=>k!=='email' && k!=='phu_cap_dem')],
      ['Phụ cấp làm đêm',['phu_cap_dem']],
    ];
    panel.className='settings-sections';
    panel.replaceChildren();
    if(group==='accounts') {
      panel.innerHTML=`<form class="card stack" data-password><h2>Đổi mật khẩu</h2><p>${escapeHtml(data.account.full_name)} · ${escapeHtml(data.account.staff_code)}</p>
        <label>Mật khẩu hiện tại<input required type="password" name="current_password" autocomplete="current-password"></label>
        <label>Mật khẩu mới<input required minlength="8" type="password" name="new_password" autocomplete="new-password"></label>
        <label>Nhập lại mật khẩu mới<input required type="password" name="confirmation" autocomplete="new-password"></label>
        <button type="submit">Đổi mật khẩu</button><p role="alert"></p></form>`;
      bindSubmit(panel.querySelector('[data-password]'),async form=>{
        const {current_password,new_password,confirmation}=Object.fromEntries(new FormData(form));
        if(new_password!==confirmation)throw Error('Hai lần nhập mật khẩu mới chưa khớp.');
        const result=await api.post('/management/password',{current_password,new_password});
        if(!result?.changed)throw Error('Chưa nhận được xác nhận đổi mật khẩu.');
        form.reset();showToast('Đã đổi mật khẩu.');
      });
    }
    for (const [title,keys] of sections) {
      const form=document.createElement('form');
      form.className='card stack';
      form.innerHTML=`<h2>${title}</h2>`+keys.map(k=>`<label class="stack">${labels[k]}<input name="${k}" ${k==='email'?'type="email" maxlength="254"':'type="number" min="0" step="1" required'} value="${escapeHtml(String(k==='email'?data.email:data.limits[k]))}"></label>`).join('')+
        '<p role="alert" class="field-error"></p><button class="btn-primary" type="submit">Lưu cài đặt</button>';
      panel.append(form);
      form.onsubmit=async event=>{
        event.preventDefault();
        const button=form.querySelector('button'), error=form.querySelector('[role=alert]');
        if(button.disabled)return;
        const values=Object.fromEntries(keys.map(k=>[k,k==='email'?form.elements[k].value.trim():form.elements[k].valueAsNumber]));
        if ('phu_cap_dem' in values && values.phu_cap_dem<30) {
          if(!window.confirm('Xác nhận lưu mức phụ cấp làm đêm dưới 30%?'))return;
          values.confirm_night_rate=true;
        }
        button.disabled=true; error.textContent='';
        try {
          const saved=await api.patch(endpoint,values);
          if (!keys.every(k=>(k==='email'?saved?.email:saved?.limits?.[k])===values[k])) throw new Error('Chưa nhận được xác nhận lưu. Tải lại để kiểm tra.');
          showToast('Đã lưu '+title.toLocaleLowerCase('vi')+'.');
        } catch(e){error.textContent=Object.values(e.fields??{}).join(' ')||e.message;}
        finally{button.disabled=false;}
      };
    }
  } catch(e){renderState(panel,{type:'error',message:e.message,actionLabel:'Thử lại',onAction:()=>mountWorkforceSettings(panel,group)});}
}

function bindSubmit(form,save) {
  form.onsubmit=async event=>{
    event.preventDefault();
    const button=form.querySelector('[type=submit]'),error=form.querySelector('[role=alert]');
    if(button.disabled)return;
    button.disabled=true;error.textContent='';
    try {await save(form);}
    catch(e){error.textContent=Object.values(e.fields??{}).join(' ')||e.message;}
    finally{button.disabled=false;}
  };
}
