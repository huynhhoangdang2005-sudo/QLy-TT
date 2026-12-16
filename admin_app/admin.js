/* React interface. The Python server remains responsible for data and validation. */
const h = React.createElement;
const TOKEN_KEY = 'tronha-admin-token';

function Field({ label, name, type = 'text', required = false, ...props }) {
  return h('label', null, label, h('input', { name, type, required, ...props }));
}

function Modal({ title, eyebrow, children, onClose }) {
  return h('div', { className: 'modal-backdrop', onMouseDown: e => e.target === e.currentTarget && onClose() },
    h('section', { className: 'modal card', role: 'dialog', 'aria-modal': 'true' },
      h('button', { className: 'x', type: 'button', onClick: onClose, 'aria-label': 'Đóng' }, '×'),
      h('p', { className: 'eyebrow' }, eyebrow), h('h2', null, title), children));
}

function App() {
  const [token, setToken] = React.useState(localStorage.getItem(TOKEN_KEY) || '');
  const [user, setUser] = React.useState(null);
  const [data, setData] = React.useState({ buildings: [], rooms: [], contracts: [] });
  const [authError, setAuthError] = React.useState('');
  const [modal, setModal] = React.useState('');
  const [formError, setFormError] = React.useState('');
  const [busy, setBusy] = React.useState(false);
  const [page, setPage] = React.useState('overview');

  async function api(path, body, auth = token) {
    const response = await fetch(path, {
      method: body ? 'POST' : 'GET',
      headers: { 'Content-Type': 'application/json', ...(auth ? { Authorization: `Bearer ${auth}` } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {})
    });
    let result = {};
    try { result = await response.json(); } catch (_) { /* Binary responses are read separately. */ }
    if (!response.ok) throw new Error(result.error || 'Không thực hiện được yêu cầu.');
    return result;
  }

  async function refresh(currentToken = token) {
    const me = await api('/api/me', null, currentToken);
    if (me.role !== 'admin') throw new Error('Tài khoản này không có quyền chủ trọ.');
    const overview = await api('/api/admin/overview', null, currentToken);
    setUser(me); setData(overview);
  }

  React.useEffect(() => {
    if (!token) return;
    refresh(token).catch(() => { localStorage.removeItem(TOKEN_KEY); setToken(''); setUser(null); });
  }, []);

  async function login(event) {
    event.preventDefault(); setAuthError(''); setBusy(true);
    const values = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const result = await api('/api/login', values, '');
      if (result.role !== 'admin') throw new Error('Chỉ tài khoản chủ trọ được đăng nhập trang này.');
      localStorage.setItem(TOKEN_KEY, result.token); setToken(result.token); await refresh(result.token);
    } catch (error) { setAuthError(error.message); }
    finally { setBusy(false); }
  }

  async function setup(event) {
    event.preventDefault(); setAuthError(''); setBusy(true); const form = event.currentTarget;
    try {
      await api('/api/setup-admin', Object.fromEntries(new FormData(event.currentTarget)), '');
      setAuthError('Đã tạo tài khoản chủ trọ. Hãy đăng nhập.'); form.reset();
    } catch (error) { setAuthError(error.message); }
    finally { setBusy(false); }
  }

  async function logout() {
    try { await api('/api/logout', {}); } catch (_) { /* Clear local session even if server is offline. */ }
    localStorage.removeItem(TOKEN_KEY); setToken(''); setUser(null); setData({ buildings: [], rooms: [], contracts: [] });
  }

  function openModal(which) { setFormError(''); setModal(which); }

  async function saveRoom(event) {
    event.preventDefault(); setBusy(true); setFormError('');
    try {
      await api('/api/admin/rooms', Object.fromEntries(new FormData(event.currentTarget)));
      setModal(''); await refresh();
    } catch (error) { setFormError(error.message); }
    finally { setBusy(false); }
  }

  async function saveContract(event) {
    event.preventDefault(); setBusy(true); setFormError('');
    const form = event.currentTarget, values = Object.fromEntries(new FormData(form)), file = values.id_image_file;
    if (!file || !file.size) { setFormError('Vui lòng tải ảnh CCCD.'); setBusy(false); return; }
    if (file.size > 5 * 1024 * 1024) { setFormError('Ảnh CCCD tối đa 5 MB.'); setBusy(false); return; }
    try {
      values.id_image = await new Promise((resolve, reject) => {
        const reader = new FileReader(); reader.onload = () => resolve(reader.result); reader.onerror = () => reject(new Error('Không đọc được ảnh CCCD.')); reader.readAsDataURL(file);
      });
      delete values.id_image_file;
      await api('/api/admin/contracts', values); setModal(''); await refresh();
    } catch (error) { setFormError(error.message); }
    finally { setBusy(false); }
  }

  async function viewIdImage(contractId) {
    try {
      const response = await fetch(`/api/admin/id-image?contract=${encodeURIComponent(contractId)}`, { headers: { Authorization: `Bearer ${token}` } });
      if (!response.ok) throw new Error('Không tải được ảnh CCCD.');
      const objectUrl = URL.createObjectURL(await response.blob()); window.open(objectUrl, '_blank', 'noopener');
      setTimeout(() => URL.revokeObjectURL(objectUrl), 60000);
    } catch (error) { window.alert(error.message); }
  }

  if (!user) return h(React.Fragment, null,
    h('header', null, h(Brand), h('span', null, 'Cổng quản lý')),
    h('main', null, h('section', { className: 'card narrow' },
      h('p', { className: 'eyebrow' }, 'CỔNG QUẢN LÝ'), h('h1', null, 'Chủ trọ đăng nhập'),
      h('p', null, 'Quản lý dãy trọ và hợp đồng trên trình duyệt.'),
      h('form', { onSubmit: login }, h(Field, { label: 'Tên đăng nhập', name: 'username', autoComplete: 'username', required: true }),
        h(Field, { label: 'Mật khẩu', name: 'password', type: 'password', autoComplete: 'current-password', required: true }),
        h('button', { className: 'primary', disabled: busy }, busy ? 'Đang xử lý…' : 'Đăng nhập')),
      h('p', { className: 'error', role: 'alert' }, authError),
      h('details', null, h('summary', null, 'Tạo admin lần đầu'),
        h('form', { onSubmit: setup }, h(Field, { label: 'Tên đăng nhập mới', name: 'username', minLength: 3, required: true }),
          h(Field, { label: 'Mật khẩu mới (ít nhất 10 ký tự)', name: 'password', type: 'password', minLength: 10, required: true }),
          h('button', { disabled: busy }, 'Tạo tài khoản chủ trọ'))))));

  const vacant = data.rooms.filter(room => room.status === 'Trống');
  const nav = [['overview','Tổng quan'],['rooms','Quản lý phòng'],['tenants','Khách thuê & CCCD'],['contracts','Hợp đồng điện tử'],['billing','Điện nước & Hóa đơn'],['maintenance','Báo cáo sự cố']];
  const activeContracts = data.contracts.filter(x => x.status === 'Đang thuê');
  const title = (nav.find(x => x[0] === page) || nav[0])[1];
  const table = (heads, rows, empty) => h('div', { className: 'table-wrap' }, rows.length ? h('table', null,
    h('thead', null, h('tr', null, ...heads.map(x => h('th', { key: x }, x)))),
    h('tbody', null, ...rows)) : h('p', { className: 'empty' }, empty));
  const row = (...cells) => h('tr', { key: cells[0] }, ...cells.map((cell, i) => h('td', { key: i }, cell)));
  let content;
  if (page === 'overview') content = h(React.Fragment, null,
    h('div', { className: 'metrics' }, ...[
      ['Tổng số phòng', data.stats?.rooms || 0],['Đang cho thuê', data.stats?.occupied || 0],['Còn trống', data.stats?.vacant || 0],['Hóa đơn chưa thanh toán', data.stats?.unpaid || 0]
    ].map(([label,value]) => h('section', { className: 'metric card', key: label }, h('span', null, label), h('b', null, value)))),
    h('section', { className: 'card' }, h('div', { className: 'section-head' }, h('div', null, h('p', { className: 'eyebrow' }, 'TỔNG QUAN'), h('h2', null, 'Phòng theo dãy')), h('button', { onClick: () => openModal('room') }, '＋ Thêm phòng')),
      h('div', { className: 'building-list' }, data.buildings.length ? data.buildings.map(b => h('div', { className:'building', key:b.building }, h('b',null,b.building), `${b.rooms} phòng · ${b.vacant || 0} còn trống`)) : h('p',{className:'empty'},'Database chưa có dãy nhà.')),
      h('div', { className: 'room-grid' }, data.rooms.map(r => h('article', { className:`room-card ${r.status==='Trống'?'vacant':''}`, key:r.id }, h('b',null,r.id), h('span',null,r.status), h('small',null,`${r.building} · ${money(r.rent)}`), h('small',null,r.tenant || 'Chưa có người thuê'))))),
    h('section', { className: 'card' }, h('div', { className:'section-head' }, h('div',null,h('p',{className:'eyebrow'},'CÔNG NỢ HIỆN TẠI'),h('h2',null,'Hóa đơn chưa thanh toán')),h('b',null,money(data.stats?.unpaid_total))),
      table(['Tháng','Phòng','Người thuê','Hạn thanh toán','Trạng thái','Tổng tiền'],data.invoices.filter(x=>x.status!=='Đã thanh toán').slice(0,8).map(x=>row(x.id,x.room_id,x.tenant,x.due,x.status,money(x.total))),'Chưa có hóa đơn chưa thanh toán.')));
  else if (page === 'rooms') content = h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'TÀI SẢN'),h('h2',null,'Danh sách phòng')),h('button',{className:'primary',onClick:()=>openModal('room')},'＋ Thêm phòng')),table(['Dãy','Phòng','Tầng','Diện tích','Giá thuê','Tình trạng','Khách thuê'],data.rooms.map(r=>row(r.building,r.id,r.floor||'—',r.size?`${r.size} m²`:'—',money(r.rent),r.status,r.tenant||'—')),'Chưa có phòng.'));
  else if (page === 'tenants') content = h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'HỒ SƠ NGƯỜI THUÊ'),h('h2',null,'Người thuê và CCCD'))),table(['Người thuê','Điện thoại','Phòng','Ngày sinh','Trạng thái','CCCD'],activeContracts.map(c=>row(c.id,h(React.Fragment,null,c.tenant,h('small',null,h('br'),c.email||'')),c.phone,c.room_id,c.birth_date||'—',c.status,c.has_id?h('button',{className:'link',onClick:()=>viewIdImage(c.id)},'Xem ảnh CCCD'):'Chưa có ảnh')),'Chưa có hợp đồng đang thuê.'));
  else if (page === 'contracts') content = h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'HỒ SƠ THUÊ'),h('h2',null,'Hợp đồng')),h('button',{className:'primary',onClick:()=>openModal('contract'),disabled:!vacant.length},'＋ Lập hợp đồng')),table(['Mã HĐ','Người thuê','Phòng','Ngày bắt đầu','Ngày kết thúc','Tiền thuê','Trạng thái'],data.contracts.map(c=>row(c.id,c.tenant,c.room_id,c.start_date,c.end_date||'—',money(c.rent),c.status)),'Chưa có hợp đồng.'));
  else if (page === 'billing') content = h(React.Fragment,null,
    h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'THU CHI'),h('h2',null,'Hóa đơn')),h('b',null,`Còn phải thu: ${money(data.stats?.unpaid_total)}`)),table(['Tháng','Phòng','Người thuê','Hạn thanh toán','Trạng thái','Tổng tiền'],data.invoices.map(x=>row(x.id,x.room_id,x.tenant,x.due,x.status,money(x.total))),'Chưa có hóa đơn.')),
    h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'CHỈ SỐ KHÁCH GỬI'),h('h2',null,'Điện và nước')),null),table(['Tháng','Phòng','Người thuê','Loại','Chỉ số trước','Chỉ số mới','Tiêu thụ','Trạng thái'],data.readings.map(x=>row(x.id,x.room_id,x.tenant,x.utility,x.previous_reading??'—',x.reading,x.usage??'—',x.status)),'Chưa có chỉ số điện/nước được gửi từ ứng dụng khách thuê.')),
    h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'LỊCH SỬ'),h('h2',null,'Thanh toán đã ghi nhận'))),table(['Ngày','Người thuê','Phòng','Nội dung','Số tiền','Ghi chú'],data.payments.map(x=>row(x.id,x.date,x.tenant,x.room,x.description,money(x.amount),x.note||'—')),'Chưa có thanh toán được ghi nhận.')));
  else if (page === 'maintenance') content = h('section',{className:'card'},h('p',{className:'eyebrow'},'BẢO TRÌ'),h2(null,'Yêu cầu sửa chữa'),h('p',{className:'empty'},'Database hiện chưa có bảng lưu yêu cầu bảo trì nên chưa có dữ liệu để hiển thị.'));
  else content = h('section',{className:'card'},h('div',{className:'section-head'},h('div',null,h('p',{className:'eyebrow'},'KHÁCH QUAN TÂM'),h('h2',null,'Danh sách liên hệ')),null),table(['Tên','Điện thoại','Email','Phòng quan tâm','Ngày liên hệ','Trạng thái'],data.leads.map(x=>row(x.id,x.name,x.phone,x.email||'—',x.room_id||'—',x.contact_date||'—',x.status||'—')),'Chưa có khách quan tâm.'));
  return h(React.Fragment, null,
    h('div', { className:'admin-layout' }, h('aside',{className:'sidebar'},h(Brand),h('div',{className:'property-chip'},h('span',null,'⌂'),h('div',null,h('b',null,data.buildings[0]?.building||'Nhà trọ'),h('small',null,`${data.stats?.rooms||0} phòng `))),h('p',{className:'nav-label'},'QUẢN LÝ NHÀ TRỌ'),...nav.map(([id,label])=>h('button',{key:id,className:`nav-item ${page===id?'selected':''}`,onClick:()=>setPage(id)},h('span',null,({overview:'▦',rooms:'⌂',tenants:'♙',contracts:'▤',billing:'▧',maintenance:'⚒',leads:'♧'})[id]),label)),h('div',{className:'sidebar-bottom'},h('span',null,user.name),h('button',{className:'quiet',onClick:logout},'⇥ Đăng xuất'))),
      h('main',{className:'workspace'},h('header',{className:'topbar'},h('div',null,'Không gian làm việc　›　',data.buildings[0]?.building||'Nhà trọ'),h('div',{className:'header-actions'},h('span',null,user.name),h('button',{className:'quiet',onClick:()=>refresh()},'↻ Làm mới'))),
      h('div',{className:'page-heading'},h('div',null,h('p',{className:'eyebrow'},`${data.buildings[0]?.building||'NHÀ TRỌ'}　·　${new Date().toLocaleDateString('vi-VN',{month:'long',year:'numeric'}).toUpperCase()}`),h('h1',null,page==='overview'?'Tổng quan nhà trọ':title),h('p',null,page==='overview'?'Theo dõi hoạt động và tình hình phòng hiện tại.':'Theo dõi và quản lý thông tin nhà trọ của bạn tại một nơi.')),page==='overview'||page==='contracts'?h('button',{className:'primary',onClick:()=>openModal('contract'),disabled:!vacant.length},'＋ Lập hợp đồng'):null),content,
      h('footer',null,`© ${new Date().getFullYear()} Nhà trọ An Nhiên · Thông tin nhà trọ được cập nhật thường xuyên`)),
    modal === 'room' && h(Modal, { title: 'Thêm phòng vào dãy', eyebrow: 'THÔNG TIN TÀI SẢN', onClose: () => setModal('') },
      h('form', { onSubmit: saveRoom }, h(Field, { label: 'Tên dãy', name: 'building', placeholder: 'Dãy A', required: true }), h(Field, { label: 'Mã phòng', name: 'id', placeholder: 'A01', required: true }),
        h('div', { className: 'two' }, h(Field, { label: 'Tầng', name: 'floor' }), h(Field, { label: 'Diện tích (m²)', name: 'size', type: 'number', min: 0, step: '0.1', defaultValue: '0' })),
        h(Field, { label: 'Giá thuê/tháng', name: 'rent', type: 'number', min: 0, defaultValue: '0', required: true }), h('label', null, 'Ghi chú', h('textarea', { name: 'note' })),
        h('button', { className: 'primary', disabled: busy }, 'Lưu phòng'), h('p', { className: 'error', role: 'alert' }, formError))),
    modal === 'contract' && h(Modal, { title: 'Thông tin người thuê', eyebrow: 'QUY TRÌNH KÝ HỢP ĐỒNG', onClose: () => setModal('') },
      h('form', { onSubmit: saveContract }, h('p', { className: 'callout' }, 'Chỉ lập hợp đồng khi người thuê đủ 18 tuổi. Ảnh CCCD được lưu trong cơ sở dữ liệu và chỉ chủ trọ đăng nhập mới xem được.'),
        h('div', { className: 'two' }, h(Field, { label: 'Mã hợp đồng', name: 'id', required: true }), h('label', null, 'Phòng còn trống', h('select', { name: 'room_id', required: true }, vacant.map(room => h('option', { value: room.id, key: room.id }, `${room.building} · ${room.id}`))))),
        h(Field, { label: 'Họ tên', name: 'tenant', required: true }), h('div', { className: 'two' }, h(Field, { label: 'Số điện thoại', name: 'phone', required: true }), h(Field, { label: 'Email', name: 'email', type: 'email' })),
        h('div', { className: 'two' }, h(Field, { label: 'Ngày sinh', name: 'birth_date', type: 'date', required: true }), h(Field, { label: 'Ảnh CCCD', name: 'id_image_file', type: 'file', accept: 'image/jpeg,image/png,image/webp', required: true })),
        h('div', { className: 'two' }, h(Field, { label: 'Ngày bắt đầu', name: 'start_date', type: 'date', required: true }), h(Field, { label: 'Ngày kết thúc', name: 'end_date', type: 'date' })),
        h('div', { className: 'two' }, h(Field, { label: 'Tiền thuê/tháng', name: 'rent', type: 'number', min: 0, required: true }), h(Field, { label: 'Tiền cọc', name: 'deposit', type: 'number', min: 0, defaultValue: '0' })),
        h(Field, { label: 'Ngày đóng tiền', name: 'due_day', type: 'number', min: 1, max: 28, defaultValue: '5' }), h('button', { className: 'primary', disabled: busy }, 'Lưu hợp đồng'), h('p', { className: 'error', role: 'alert' }, formError)))));
}

function Brand() { return h('div', { className: 'brand' }, h('span', null, '⌂'), h('div', null, h('b', null, 'Nhà trọ An Nhiên'), h('small', null, 'Quản lý dãy trọ'))); }
function money(value) { return Number(value || 0).toLocaleString('vi-VN') + ' ₫'; }

ReactDOM.createRoot(document.getElementById('root')).render(h(App));
