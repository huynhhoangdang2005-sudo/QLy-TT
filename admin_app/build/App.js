import React, { useEffect, useRef, useState } from './react-bridge.js';
function Icon({ name, size = 20, className = '' }) {
    const paths = {
        home: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "m3 10 9-7 9 7v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z" }),
            React.createElement("path", { d: "M9 21v-8h6v8" })),
        grid: React.createElement(React.Fragment, null,
            React.createElement("rect", { x: "3", y: "3", width: "7", height: "7", rx: "1.5" }),
            React.createElement("rect", { x: "14", y: "3", width: "7", height: "7", rx: "1.5" }),
            React.createElement("rect", { x: "3", y: "14", width: "7", height: "7", rx: "1.5" }),
            React.createElement("rect", { x: "14", y: "14", width: "7", height: "7", rx: "1.5" })),
        users: React.createElement(React.Fragment, null,
            React.createElement("circle", { cx: "9", cy: "8", r: "3" }),
            React.createElement("path", { d: "M3 21v-3a6 6 0 0 1 12 0v3M16 5a3 3 0 0 1 0 6m2 4c3 0 4 3 4 6" })),
        file: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M14 3H5v18h14V8Z" }),
            React.createElement("path", { d: "M14 3v6h5M8 13h8m-8 4h5" })),
        bill: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M5 3h14v19l-3-2-4 2-4-2-3 2Z" }),
            React.createElement("path", { d: "M8 7h8m-8 4h8m-8 4h4" })),
        tool: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "m14 6 4 4 4-4a7 7 0 0 1-9 9l-7 7-4-4 7-7a7 7 0 0 1 9-9Z" })),
        search: React.createElement(React.Fragment, null,
            React.createElement("circle", { cx: "10.5", cy: "10.5", r: "6.5" }),
            React.createElement("path", { d: "m16 16 5 5" })),
        bell: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" })),
        arrow: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M5 12h14m-5-5 5 5-5 5" })),
        plus: React.createElement("path", { d: "M12 5v14M5 12h14" }), chevron: React.createElement("path", { d: "m9 5 7 7-7 7" }),
        close: React.createElement("path", { d: "m6 6 12 12M6 18 18 6" }), check: React.createElement("path", { d: "m5 12 4 4L19 6" }),
        download: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5" })),
        zoom: React.createElement(React.Fragment, null,
            React.createElement("circle", { cx: "10", cy: "10", r: "7" }),
            React.createElement("path", { d: "m15 15 6 6M7 10h6m-3-3v6" })),
        logout: React.createElement(React.Fragment, null,
            React.createElement("path", { d: "M9 3H4v18h5m5-14 5 5-5 5m-6-5h14" })),
    };
    return React.createElement("svg", { width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.7", strokeLinecap: "round", strokeLinejoin: "round", className: className, "aria-hidden": "true" }, paths[name]);
}
const money = (n) => n.toLocaleString('vi-VN') + ' đ';
async function compressIdImage(file) {
    const image = await createImageBitmap(file), scale = Math.min(1, 2200 / Math.max(image.width, image.height)), canvas = document.createElement('canvas');
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    image.close();
    const toBlob = (quality) => new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Không nén được ảnh CCCD.')), 'image/jpeg', quality));
    let blob = await toBlob(.86);
    if (blob.size > 2 * 1024 * 1024)
        blob = await toBlob(.72);
    if (blob.size > 2 * 1024 * 1024)
        blob = await toBlob(.60);
    return new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.onerror = () => reject(new Error('Không đọc được ảnh CCCD.')); reader.readAsDataURL(blob); });
}
const nav = [
    { label: 'Tổng quan', icon: 'grid', page: 'overview' }, { label: 'Quản lý phòng', icon: 'home', page: 'rooms' },
    { label: 'Khách hỏi thuê', icon: 'users', page: 'leads' },
    { label: 'Khách thuê & CCCD', icon: 'users', page: 'tenants' }, { label: 'Hợp đồng điện tử', icon: 'file', page: 'contracts' },
    { label: 'Điện nước', icon: 'bill', page: 'utilities' }, { label: 'Hóa đơn', icon: 'bill', page: 'invoices' }, { label: 'Báo cáo sự cố', icon: 'tool', page: 'maintenance' },
];
function Badge({ children, tone = 'green' }) {
    return React.createElement("span", { className: `inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium whitespace-nowrap ${tone === 'green' ? 'bg-emerald-50 text-emerald-700' : tone === 'amber' ? 'bg-amber-50 text-amber-800' : tone === 'red' ? 'bg-red-50 text-red-700' : 'bg-slate-100 text-slate-600'}` },
        React.createElement("span", { className: "h-1.5 w-1.5 rounded-full bg-current" }),
        children);
}
function Modal({ title, children, close, wide = false }) {
    const ref = useRef(null);
    useEffect(() => { ref.current?.showModal(); }, []);
    return React.createElement("dialog", { ref: ref, onCancel: close, onClick: e => { if (e.target === e.currentTarget)
            close(); }, className: `m-auto max-h-[90vh] w-[calc(100%-32px)] rounded-2xl bg-white p-0 text-slate-800 shadow-2xl backdrop:bg-slate-950/40 ${wide ? 'max-w-4xl' : 'max-w-lg'}` },
        React.createElement("div", { className: "flex items-center justify-between border-b border-slate-200 px-6 py-4" },
            React.createElement("h2", { className: "text-lg font-semibold" }, title),
            React.createElement("button", { "aria-label": "\u0110\u00F3ng", onClick: close, className: "flex h-11 w-11 items-center justify-center rounded-lg hover:bg-slate-100" },
                React.createElement(Icon, { name: "close" }))),
        children);
}
function SignaturePad({ onChange, label }) {
    const canvas = useRef(null);
    const drawing = useRef(false);
    const point = (event) => {
        const element = canvas.current, rect = element.getBoundingClientRect();
        return [(event.clientX - rect.left) * element.width / rect.width, (event.clientY - rect.top) * element.height / rect.height];
    };
    const start = (event) => {
        const element = canvas.current, ctx = element.getContext('2d'), [x, y] = point(event);
        element.setPointerCapture(event.pointerId);
        drawing.current = true;
        ctx.strokeStyle = '#0f172a';
        ctx.lineWidth = 3;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        ctx.beginPath();
        ctx.moveTo(x, y);
    };
    const move = (event) => {
        if (!drawing.current)
            return;
        const [x, y] = point(event), ctx = canvas.current.getContext('2d');
        ctx.lineTo(x, y);
        ctx.stroke();
    };
    const stop = () => { if (!drawing.current)
        return; drawing.current = false; onChange(canvas.current.toDataURL('image/png')); };
    const clear = () => { const c = canvas.current; c.getContext('2d').clearRect(0, 0, c.width, c.height); onChange(''); };
    return React.createElement("div", null,
        React.createElement("label", { className: "mb-2 block text-sm font-medium" }, label),
        React.createElement("canvas", { ref: canvas, width: 900, height: 200, onPointerDown: start, onPointerMove: move, onPointerUp: stop, onPointerCancel: stop, className: "h-36 w-full touch-none rounded-lg border border-slate-300 bg-white" }),
        React.createElement("button", { type: "button", onClick: clear, className: "mt-2 min-h-9 text-sm text-teal-700" }, "X\u00F3a ch\u1EEF k\u00FD v\u00E0 k\u00FD l\u1EA1i"));
}
function App() {
    const [token, setToken] = useState(localStorage.getItem('tronha-admin-token') || '');
    const [user, setUser] = useState(null);
    const [loginError, setLoginError] = useState('');
    const [adminConfigured, setAdminConfigured] = useState(true);
    const [setupMode, setSetupMode] = useState(false);
    const [setupError, setSetupError] = useState('');
    const [setupMessage, setSetupMessage] = useState('');
    const [idImageUrl, setIdImageUrl] = useState('');
    const [idBackImageUrl, setIdBackImageUrl] = useState('');
    const [overview, setOverview] = useState({ buildings: [], contracts: [], invoices: [], readings: [], payments: [], leads: [], stats: {} });
    const [page, setPage] = useState('overview');
    const [rooms, setRooms] = useState([]);
    const [filter, setFilter] = useState('all');
    const [floor, setFloor] = useState('all');
    const [search, setSearch] = useState('');
    const [modal, setModal] = useState(null);
    const [ratesRoomId, setRatesRoomId] = useState('');
    const [selected, setSelected] = useState({ id: '', floor: 0, name: '', status: 'empty', rent: 0, area: 0, building: '' });
    const [toast, setToast] = useState('');
    const [approved, setApproved] = useState([]);
    const [rejected, setRejected] = useState([]);
    const [contractFilter, setContractFilter] = useState('all');
    const [signed, setSigned] = useState([]);
    const [readings, setReadings] = useState({});
    const [sent, setSent] = useState(false);
    const [resolved, setResolved] = useState([]);
    const [invoiceDetails, setInvoiceDetails] = useState(null);
    const [contractDocument, setContractDocument] = useState(null);
    const [contractFormError, setContractFormError] = useState('');
    const [contractLoadError, setContractLoadError] = useState('');
    const [idScanStatus, setIdScanStatus] = useState('');
    const [idValidationWarnings, setIdValidationWarnings] = useState([]);
    const [lastScannedIdFile, setLastScannedIdFile] = useState(null);
    const [lastScannedIdSide, setLastScannedIdSide] = useState('front');
    const [frontIdCaptured, setFrontIdCaptured] = useState(false);
    const [backIdCaptured, setBackIdCaptured] = useState(false);
    const [frontIdPreview, setFrontIdPreview] = useState('');
    const [backIdPreview, setBackIdPreview] = useState('');
    const [idExtractionMethod, setIdExtractionMethod] = useState('manual');
    const [identityConfirmed, setIdentityConfirmed] = useState(false);
    const [landlordSignature, setLandlordSignature] = useState('');
    const [landlordConsent, setLandlordConsent] = useState(false);
    const [workflowData, setWorkflowData] = useState({ deposits: [], assets: [], handovers: [], services: [], moveouts: [], liquidations: [], close_readings: [], transfers: [], renewals: [] });
    const [landlordProfile, setLandlordProfile] = useState({});
    const [roomAssetSelection, setRoomAssetSelection] = useState([]);
    const [customRoomAsset, setCustomRoomAsset] = useState('');
    const [roomAssetSaving, setRoomAssetSaving] = useState(false);
    const [workflowContract, setWorkflowContract] = useState(null);
    const [renewalSignature, setRenewalSignature] = useState('');
    const [renewalConsent, setRenewalConsent] = useState(false);
    const [workflowLead, setWorkflowLead] = useState(null);
    const [workflowCloseDraft, setWorkflowCloseDraft] = useState(null);
    const date = new Date();
    const todayLocal = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    const monthLocal = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
    const monthLabel = `Tháng ${String(date.getMonth() + 1).padStart(2, '0')}, ${date.getFullYear()}`;
    const api = async (path, body) => {
        let r;
        try {
            r = await fetch(path, { method: body ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
        }
        catch {
            throw new Error('Không kết nối được tới máy chủ. Kiểm tra Terminal đang chạy server rồi thử lại.');
        }
        let d;
        try {
            d = await r.json();
        }
        catch {
            throw new Error('Máy chủ trả phản hồi không đọc được. Kiểm tra lỗi trong Terminal chạy server.');
        }
        if (!r.ok)
            throw new Error(d.error || 'Không thực hiện được yêu cầu');
        return d;
    };
    const refresh = async (t = token) => { const me = await fetch('/api/me', { headers: { Authorization: `Bearer ${t}` } }).then(r => r.json()); if (!me.role || me.role !== 'admin')
        throw new Error(me.error || 'Tài khoản không có quyền quản trị'); const d = await fetch('/api/admin/overview', { headers: { Authorization: `Bearer ${t}` } }).then(r => r.json()); const w = await fetch('/api/admin/workflow', { headers: { Authorization: `Bearer ${t}` } }).then(r => r.json()); setUser({ name: me.name }); setOverview(d); setLandlordProfile(d.landlord_profile || {}); setWorkflowData(w); setRooms((d.rooms || []).map((r) => ({ id: String(r.id), floor: Number(r.floor) || 0, name: r.tenant || '', status: r.status === 'Trống' ? 'empty' : (['Chờ bàn giao', 'Đã đặt cọc', 'Chờ ký hợp đồng'].includes(r.status) ? 'pending' : 'rented'), rent: Number(r.rent) || 0, area: Number(r.size) || 0, building: r.building || '', phone: r.phone || '', ...(d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)) ? { birth_date: d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)).birth_date, contractId: d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)).id, contractStatus: d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)).status, hasId: !!d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)).has_id, isDemoImage: d.contracts.find((c) => c.room_id === r.id && ['Đang thuê', 'Chờ bàn giao', 'Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status)).id_image_mime === 'image/svg+xml' } : {}) }))); };
    useEffect(() => { if (token)
        refresh(token).catch(() => { localStorage.removeItem('tronha-admin-token'); setToken(''); setUser(null); }); }, []);
    useEffect(() => { fetch('/api/setup-status').then(r => r.json()).then(d => setAdminConfigured(!!d.admin_configured)).catch(() => { }); }, []);
    useEffect(() => { if (!token)
        return; const timer = setInterval(() => { if (!document.hidden)
        refresh(token).catch(() => { }); }, 5000); return () => clearInterval(timer); }, [token]);
    useEffect(() => { if (modal !== 'room' || !selected.id)
        return; const saved = workflowData.assets.filter((asset) => String(asset.room_id) === String(selected.id)).map((asset) => asset.name); setRoomAssetSelection(saved.map((name) => roomAssetOptions.find(option => option.toLocaleLowerCase('vi-VN') === name.toLocaleLowerCase('vi-VN')) || name)); setCustomRoomAsset(''); }, [modal, selected.id]);
    useEffect(() => { if (modal !== 'contract' || !contractDocument || contractDocument.legacy || !token)
        return; let active = true; const sync = () => api(`/api/admin/contract-document?contract=${encodeURIComponent(contractDocument.contract_id)}`).then((d) => { if (active)
        setContractDocument(d); }).catch(() => { }); const timer = setInterval(sync, 5000); return () => { active = false; clearInterval(timer); }; }, [modal, contractDocument?.contract_id, contractDocument?.legacy, token]);
    useEffect(() => { let cancelled = false; const urls = []; const loadImage = async (side) => { const r = await fetch(`/api/admin/id-image?contract=${encodeURIComponent(selected.contractId || '')}&side=${side}`, { headers: { Authorization: `Bearer ${token}` } }); if (!r.ok)
        return ''; const url = URL.createObjectURL(await r.blob()); urls.push(url); return url; }; if (modal === 'kyc' && selected.hasId && selected.contractId && token) {
        Promise.all([loadImage('front'), loadImage('back')]).then(([front, back]) => { if (cancelled) {
            urls.forEach(URL.revokeObjectURL);
            return;
        } setIdImageUrl(front); setIdBackImageUrl(back); }).catch(() => { setIdImageUrl(''); setIdBackImageUrl(''); });
    }
    else {
        setIdImageUrl('');
        setIdBackImageUrl('');
    } return () => { cancelled = true; urls.forEach(URL.revokeObjectURL); }; }, [modal, selected.contractId, selected.hasId, token]);
    useEffect(() => { if (toast) {
        const id = setTimeout(() => setToast(''), 4500);
        return () => clearTimeout(id);
    } }, [toast]);
    const notify = (s) => setToast(s);
    const reviewReading = async (readingId, action) => {
        const successMessage = action === 'approve' ? 'Đã duyệt chỉ số và cập nhật hóa đơn.' : 'Đã từ chối chỉ số.';
        try {
            await api('/api/admin/reading-review', { reading: readingId, action });
        }
        catch (error) {
            notify(error?.message || 'Không gửi được yêu cầu duyệt tới máy chủ.');
            return;
        }
        try {
            await refresh();
            notify(successMessage);
        }
        catch (error) {
            notify(`${successMessage} Chưa tải lại được danh sách; hãy tải lại trang.`);
        }
    };
    const saveRoomAssets = async () => {
        setRoomAssetSaving(true);
        try {
            await api('/api/admin/workflow/assets/room', { room_id: selected.id, assets: roomAssetSelection });
            notify('Đã lưu danh sách nội thất cho phòng');
            try {
                await refresh();
            }
            catch (err) {
                notify(`Đã lưu nội thất, nhưng tải lại dữ liệu thất bại: ${err.message}`);
            }
        }
        catch (err) {
            notify(`Không lưu được nội thất: ${err.message}`);
        }
        finally {
            setRoomAssetSaving(false);
        }
    };
    const navigate = (p) => { setPage(p); setSearch(''); setFilter('all'); };
    const rented = rooms.filter(r => r.status === 'rented');
    const workflowToday = todayLocal;
    const hasReturnRecord = (id) => workflowData.handovers.some((h) => String(h.contract_id) === String(id) && h.type === 'Trả phòng');
    const revenueThisMonth = (overview.invoices || []).filter((i) => i.month === monthLocal && i.status === 'Đã thanh toán').reduce((sum, i) => sum + Number(i.total || 0), 0);
    const underage = selected.birth_date ? ((date.getFullYear() - Number(selected.birth_date.slice(0, 4)) - (date.toISOString().slice(5, 10) < selected.birth_date.slice(5, 10) ? 1 : 0)) < 18) : false;
    const selectedRoomDeposit = workflowData.deposits.find((d) => String(d.room_id) === String(selected.id) && d.status === 'Đang giữ');
    const defaultFurnishings = ['Tủ lạnh', 'Máy lạnh', 'Máy giặt', 'Bếp', 'Tủ quần áo'];
    const roomAssetOptions = Array.from(new Map([...defaultFurnishings, ...workflowData.assets.filter((a) => String(a.room_id) === String(selected.id)).map((a) => a.name)].map((name) => [name.trim().toLocaleLowerCase('vi-VN'), name])).values());
    const currentWorkflowAssets = workflowData.assets.filter((asset) => workflowContract && String(asset.room_id) === String(workflowContract.room_id));
    const previousHandover = workflowContract && workflowData.handovers.find((record) => String(record.contract_id) === String(workflowContract.contract_id || workflowContract.id) && record.type === 'Bàn giao');
    const returnAssets = previousHandover?.items?.length ? previousHandover.items : currentWorkflowAssets;
    const birthYear = selected.birth_date ? Number(selected.birth_date.slice(0, 4)) : 0;
    const age = selected.birth_date ? date.getFullYear() - birthYear - (date.toISOString().slice(5, 10) < selected.birth_date.slice(5, 10) ? 1 : 0) : 0;
    const shown = rooms.filter(r => (filter === 'all' || r.status === filter) && (floor === 'all' || r.floor === Number(floor)) && `${r.id} ${r.name}`.toLowerCase().includes(search.toLowerCase()));
    const primary = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-teal-600 px-4 text-sm font-semibold text-white hover:bg-teal-700 transition-colors disabled:cursor-not-allowed disabled:bg-slate-400';
    const defaultRates = (ratesRoomId ? overview.rooms?.find((r) => String(r.id) === ratesRoomId) : overview.rooms?.[0]) || {};
    const secondary = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 text-sm font-medium text-slate-600 hover:bg-slate-50';
    const input = 'min-h-11 rounded-lg border border-slate-200 bg-white px-3 text-sm outline-none focus:border-teal-600';
    const review = (r) => { setSelected(r); setModal('kyc'); };
    const openContract = async (contract) => {
        const room = rooms.find(r => String(r.id) === String(contract.room_id));
        setSelected({ ...room, id: String(contract.room_id), floor: room?.floor || 0, name: contract.tenant || room?.name || '', status: room?.status || 'pending', rent: Number(contract.rent) || room?.rent || 0, area: room?.area || 0, building: room?.building || '', contractId: contract.id || contract.contractId, birth_date: contract.birth_date, hasId: !!contract.has_id, deposit: Number(contract.deposit) || 0, contractInfo: contract });
        setContractDocument(null);
        setContractLoadError('');
        setLandlordSignature('');
        setLandlordConsent(false);
        setModal('contract');
        try {
            setContractDocument(await api(`/api/admin/contract-document?contract=${encodeURIComponent(contract.id || contract.contractId)}`));
        }
        catch (err) {
            if (String(err.message).includes('Chưa có bản hợp đồng điện tử'))
                setContractDocument({ legacy: true, ...contract });
            else {
                setContractLoadError(err.message);
                notify(err.message);
            }
        }
    };
    const signContractAsLandlord = async () => {
        if (!landlordSignature || !landlordConsent) {
            notify('Ký tên và xác nhận đồng ý nội dung trước khi gửi.');
            return;
        }
        try {
            await api('/api/admin/contract-sign', { contract: contractDocument.contract_id, signature: landlordSignature, consent: true });
            setContractDocument(await api(`/api/admin/contract-document?contract=${encodeURIComponent(contractDocument.contract_id)}`));
            await refresh();
            notify('Đã lưu chữ ký bên cho thuê. Hợp đồng đang chờ khách thuê ký.');
        }
        catch (err) {
            notify(err.message);
        }
    };
    const scanTenantId = async (file, side = 'front') => {
        if (!file)
            return;
        for (const key of side === 'front' ? ['tenant', 'birth_date', 'tenant_id_number', 'tenant_gender', 'tenant_address'] : ['tenant_id_issue_date', 'tenant_id_issue_place']) {
            const input = document.querySelector(`[name="${key}"]`);
            if (input) {
                input.value = '';
                input.dispatchEvent(new Event('input', { bubbles: true }));
                input.dispatchEvent(new Event('change', { bubbles: true }));
            }
        }
        if (side === 'front')
            setIdExtractionMethod('manual');
        setLastScannedIdFile(file);
        setLastScannedIdSide(side);
        setIdValidationWarnings([]);
        setIdScanStatus(`Đang đọc ảnh ${side === 'front' ? 'mặt trước' : 'mặt sau'} CCCD ngay trên thiết bị…`);
        let qrIdNumber = '';
        try {
            {
                const bitmap = await createImageBitmap(file);
                const longest = Math.max(bitmap.width, bitmap.height);
                const scale = longest < 1600 ? Math.min(2, 1600 / longest) : Math.min(1, 2400 / longest);
                const canvas = document.createElement('canvas');
                canvas.width = Math.round(bitmap.width * scale);
                canvas.height = Math.round(bitmap.height * scale);
                const context = canvas.getContext('2d', { willReadFrequently: true });
                context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
                bitmap.close();
                const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
                const fillFields = (values, method, extraWarnings = []) => {
                    const toIsoDate = (value) => { if (/^\d{4}-\d{2}-\d{2}$/.test(value))
                        return value; const digits = value.replace(/\D/g, ''); if (digits.length !== 8)
                        return value; const yearFirst = /^(19|20|21|22|23)\d{6}$/.test(digits); const year = Number(yearFirst ? digits.slice(0, 4) : digits.slice(4)); const month = Number(yearFirst ? digits.slice(4, 6) : digits.slice(2, 4)); const day = Number(yearFirst ? digits.slice(6) : digits.slice(0, 2)); const parsed = new Date(year, month - 1, day); return parsed.getFullYear() === year && parsed.getMonth() === month - 1 && parsed.getDate() === day ? `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}` : value; };
                    values = { ...values };
                    for (const key of ['birth_date', 'tenant_id_issue_date'])
                        if (values[key])
                            values[key] = toIsoDate(values[key]);
                    // A scan of the reverse may only update reverse-side fields. Never
                    // allow OCR there to overwrite QR-confirmed tenant identity details.
                    const usedDefaultIssuePlace = side === 'back' && !values.tenant_id_issue_place;
                    if (side === 'back')
                        values = { tenant_id_issue_date: values.tenant_id_issue_date || '', tenant_id_issue_place: values.tenant_id_issue_place || 'Cục Cảnh sát quản lý hành chính về trật tự xã hội' };
                    else
                        values = { ...values, tenant_nationality: 'Việt Nam' };
                    const filled = [];
                    for (const [key, value] of Object.entries(values)) {
                        if (!value)
                            continue;
                        const input = document.querySelector(`[name="${key}"]`);
                        if (input) {
                            input.value = value;
                            input.dispatchEvent(new Event('input', { bubbles: true }));
                            input.dispatchEvent(new Event('change', { bubbles: true }));
                            filled.push(key);
                        }
                    }
                    const currentValue = (key) => String(values[key] || document.querySelector(`[name="${key}"]`)?.value || '').trim();
                    const checkedId = currentValue('tenant_id_number').replace(/\D/g, '');
                    const checkedBirthDate = currentValue('birth_date');
                    const checkedGender = currentValue('tenant_gender').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
                    const warnings = [...extraWarnings];
                    if (side === 'front' && checkedId && !/^\d{12}$/.test(checkedId))
                        warnings.push('Số CCCD cần đúng 12 chữ số.');
                    if (side === 'front' && /^\d{12}$/.test(checkedId)) {
                        const code = Number(checkedId[3]);
                        const expectedYear = 1900 + Math.floor(code / 2) * 100 + Number(checkedId.slice(4, 6));
                        const expectedGender = code % 2 ? 'nu' : 'nam';
                        if (/^\d{4}-\d{2}-\d{2}$/.test(checkedBirthDate) && Number(checkedBirthDate.slice(0, 4)) !== expectedYear)
                            warnings.push('Năm sinh không khớp với số CCCD; hãy đối chiếu thẻ gốc.');
                        if (checkedGender && ((expectedGender === 'nam' && /\bnu\b/.test(checkedGender)) || (expectedGender === 'nu' && /\bnam\b/.test(checkedGender))))
                            warnings.push('Giới tính không khớp với số CCCD; hãy đối chiếu thẻ gốc.');
                    }
                    setIdValidationWarnings(warnings);
                    const methodRank = { manual: 0, ocr: 1, mrz: 2, qr: 3 };
                    setIdExtractionMethod(current => (methodRank[method] || 0) > (methodRank[current] || 0) ? method : current);
                    const names = { tenant: 'họ tên', birth_date: 'ngày sinh', tenant_id_number: 'số CCCD', tenant_gender: 'giới tính', tenant_nationality: 'quốc tịch', tenant_address: 'địa chỉ thường trú', tenant_id_issue_date: 'ngày cấp', tenant_id_issue_place: 'nơi cấp' };
                    const required = side === 'back' ? ['tenant_id_issue_date', 'tenant_id_issue_place'] : ['tenant', 'birth_date', 'tenant_id_number', 'tenant_nationality', 'tenant_address'];
                    const missing = required.filter(key => !document.querySelector(`[name="${key}"]`)?.value.trim());
                    const missingText = missing.length ? ` Chưa đọc được: ${missing.map(key => names[key]).join(', ')}; hãy nhập từ thẻ gốc hoặc quét lại ${side === 'back' ? 'mặt sau' : 'mặt trước'}.${side === 'front' && missing.includes('tenant_id_number') ? ' OCR chưa lấy đủ 12 chữ số cạnh nhãn “Số/No:” trên mặt trước.' : ''}` : '';
                    const sideLabel = side === 'front' ? 'mặt trước' : 'mặt sau';
                    const unreadableMessage = side === 'front' && !qrData ? (qrFields.length ? 'Đã đọc QR nhưng dữ liệu không khớp định dạng mẫu CCCD được hỗ trợ. Hãy kiểm tra thông tin trên thẻ và nhập thủ công.' : 'Không giải mã được mã QR ở mặt trước. Hãy chụp gần, rõ vùng QR; nếu OCR cũng không nhận ra trường có nhãn, hãy nhập từ thẻ gốc.') : `Đã nhận ảnh ${sideLabel}, nhưng không nhận diện được ${side === 'back' ? 'ngày cấp/nơi cấp trên mặt sau' : 'các trường trên mặt trước'}.${missingText} Đây là lỗi nhận dạng ảnh, không có nghĩa bạn chụp sai mặt. Bạn có thể nhập thủ công.`;
                    const sourceLabel = method === 'qr' ? 'mã QR' : method === 'mrz' ? 'dòng MRZ' : 'văn bản OCR';
                    const qrFallbackNotice = side === 'front' && !qrData ? ' Không đọc được QR hợp lệ; các trường vừa điền là kết quả OCR/MRZ dự phòng và có thể sai.' : '';
                    const issuePlaceNotice = usedDefaultIssuePlace ? ' Nơi cấp được điền theo giá trị mặc định, hãy đối chiếu với thẻ gốc.' : '';
                    setIdScanStatus(filled.length ? `Đã đọc ${sourceLabel} từ ${sideLabel} và điền: ${filled.map(key => names[key]).join(', ')}.${qrFallbackNotice}${issuePlaceNotice}${missingText} Hãy đối chiếu từng trường với thẻ gốc và sửa trước khi tiếp tục.` : unreadableMessage);
                };
                const dateFromQr = (value) => { const digits = value.replace(/\D/g, ''); if (!/^\d{8}$/.test(digits))
                    return ''; const yearFirst = /^(19|20|21|22|23)\d{6}$/.test(digits); const year = Number(yearFirst ? digits.slice(0, 4) : digits.slice(4)), month = Number(yearFirst ? digits.slice(4, 6) : digits.slice(2, 4)), day = Number(yearFirst ? digits.slice(6) : digits.slice(0, 2)); const check = new Date(year, month - 1, day); return check.getFullYear() === year && check.getMonth() === month - 1 && check.getDate() === day ? `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}` : ''; };
                const stripQrFieldLabels = (value) => value.replace(/[\u200B-\u200D\uFEFF]/g, '').trim().replace(/^(?:(?:họ và tên|full\s*name|name|ngày sinh|date of birth|giới tính|sex|số định danh cá nhân|số cccd|identity card no|nơi thường trú|nơi cư trú|place of residence|permanent address|quốc tịch|nationality|ngày cấp|date of issue|date issued|nơi cấp|place of issue)\s*[:：/|—-]?\s*)+/iu, '').trim();
                const cleanResidenceValue = (value) => {
                    let clean = stripQrFieldLabels(value);
                    // OCR often truncates the English label and captures the expiry
                    // date/security text before the actual address.
                    const label = clean.match(/^(?:place\s+of\s+residen\w*|permanent\s+address|n[oơ]i\s+(?:th[ưu][oờ]ng\s+tr[úu]|c[ưu]\s+tr[úu]))\s*[:：/|—-]?\s*/iu);
                    if (label)
                        clean = clean.slice(label[0].length).trim();
                    const locality = clean.search(/(?:^|[\s,])(?:khóm|ấp|thôn|xóm|tổ|phường|xã|thị trấn|khu phố|đường)(?=$|[\s,])/iu);
                    if (locality > 0) {
                        const prefix = clean.slice(0, locality);
                        if (/\b\d{1,2}\s*\/\s*\d{4}\b|[:：>]|\b(?:residen\w*|address)\b/iu.test(prefix))
                            clean = clean.slice(locality).trim();
                    }
                    if (/^\d{1,2}\/\d{4}\s*[:：]\s*[a-z]{1,8}\b/iu.test(clean)) {
                        const locality = clean.search(/(?:^|[\s,])(?:khóm|ấp|thôn|xóm|tổ|phường|xã|thị trấn|khu phố|đường)(?=$|[\s,])/iu);
                        if (locality >= 0)
                            clean = clean.slice(locality);
                    }
                    return clean.replace(/(\d)\s*[ìíı]\s+(?=(?:phường|xã|thị trấn|khóm|ấp)(?=$|[\s,]))/iu, '$1 ')
                        .replace(/\s+\d+\s*[x×]\s+à\s*$/iu, '').replace(/\s+/g, ' ').trim();
                };
                let qrFields = [];
                let qrData = null;
                if (side === 'front') {
                    const candidates = [canvas];
                    for (const factor of [1.5, 2]) {
                        const longestSide = Math.max(canvas.width, canvas.height);
                        const ratio = Math.min(factor, 3000 / longestSide);
                        if (ratio <= 1)
                            continue;
                        const enlarged = document.createElement('canvas');
                        enlarged.width = Math.round(canvas.width * ratio);
                        enlarged.height = Math.round(canvas.height * ratio);
                        enlarged.getContext('2d').drawImage(canvas, 0, 0, enlarged.width, enlarged.height);
                        candidates.push(enlarged);
                    }
                    const addCrop = (x, y, w, h) => { const crop = document.createElement('canvas'); crop.width = Math.round(canvas.width * w); crop.height = Math.round(canvas.height * h); crop.getContext('2d').drawImage(canvas, Math.round(canvas.width * x), Math.round(canvas.height * y), crop.width, crop.height, 0, 0, crop.width, crop.height); const upscale = Math.min(3, 2400 / Math.max(crop.width, crop.height)); if (upscale > 1) {
                        const enlarged = document.createElement('canvas');
                        enlarged.width = Math.round(crop.width * upscale);
                        enlarged.height = Math.round(crop.height * upscale);
                        enlarged.getContext('2d').drawImage(crop, 0, 0, enlarged.width, enlarged.height);
                        candidates.push(enlarged);
                    }
                    else
                        candidates.push(crop); };
                    addCrop(.02, .18, .52, .76);
                    addCrop(.02, .32, .50, .64);
                    addCrop(.38, 0, .62, .72);
                    addCrop(.28, .08, .72, .84);
                    for (const angle of [90, 270]) {
                        const rotated = document.createElement('canvas');
                        rotated.width = canvas.height;
                        rotated.height = canvas.width;
                        const rotateContext = rotated.getContext('2d');
                        rotateContext.translate(rotated.width / 2, rotated.height / 2);
                        rotateContext.rotate(angle * Math.PI / 180);
                        rotateContext.drawImage(canvas, -canvas.width / 2, -canvas.height / 2);
                        candidates.push(rotated);
                    }
                    const Detector = window.BarcodeDetector;
                    for (const candidate of candidates) {
                        if (Detector) {
                            try {
                                const detector = new Detector({ formats: ['qr_code'] });
                                const found = await detector.detect(candidate);
                                const result = found.find((item) => item.rawValue?.includes('|'));
                                if (result) {
                                    qrFields = String(result.rawValue).replace(/[\r\n\0]/g, '').split('|').map((x) => x.trim());
                                    break;
                                }
                            }
                            catch { }
                        }
                        if (!window.jsQR)
                            continue;
                        const frame = candidate.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, candidate.width, candidate.height);
                        const attempts = [frame];
                        const threshold = new ImageData(new Uint8ClampedArray(frame.data), frame.width, frame.height);
                        for (let i = 0; i < threshold.data.length; i += 4) {
                            const gray = .299 * threshold.data[i] + .587 * threshold.data[i + 1] + .114 * threshold.data[i + 2];
                            const bit = gray > 150 ? 255 : 0;
                            threshold.data[i] = threshold.data[i + 1] = threshold.data[i + 2] = bit;
                        }
                        attempts.push(threshold);
                        for (const attempt of attempts) {
                            const result = window.jsQR(attempt.data, attempt.width, attempt.height, { inversionAttempts: 'attemptBoth' });
                            if (result?.data?.includes('|')) {
                                qrFields = String(result.data).replace(/[\r\n\0]/g, '').split('|').map((x) => x.trim());
                                break;
                            }
                        }
                        if (qrFields.length)
                            break;
                    }
                    const qrGender = (value) => { const normalized = value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim(); return normalized === 'nam' || normalized === 'male' || normalized === 'm' ? 'Nam' : normalized === 'nu' || normalized === 'female' || normalized === 'f' ? 'Nữ' : ''; };
                    qrIdNumber = qrFields.map(value => value.replace(/\D/g, '')).find(value => /^\d{12}$/.test(value)) || '';
                    const idCandidate = qrIdNumber || qrFields[0] || '';
                    if (qrIdNumber)
                        fillFields({ tenant_id_number: qrIdNumber }, 'qr');
                    const oldSchema = { id: idCandidate, name: qrFields[2] || '', dob: dateFromQr(qrFields[3] || ''), gender: qrGender(qrFields[4] || ''), address: qrFields[5] || '', issueDate: dateFromQr(qrFields[6] || '') };
                    const newSchema = { id: idCandidate, name: qrFields[1] || '', dob: dateFromQr(qrFields[2] || ''), gender: qrGender(qrFields[3] || ''), address: qrFields[4] || '', issueDate: dateFromQr(qrFields[5] || '') };
                    const looksLikeName = (value) => { const text = stripQrFieldLabels(value); return /[A-Za-zÀ-ỹĐđ]{2,}/u.test(text) && !/^\d+$/.test(text); };
                    if (/^\d{12}$/.test(oldSchema.id) && oldSchema.dob && oldSchema.gender && looksLikeName(oldSchema.name))
                        qrData = oldSchema;
                    else if (/^\d{12}$/.test(newSchema.id) && newSchema.dob && newSchema.gender && looksLikeName(newSchema.name))
                        qrData = newSchema;
                    if (qrIdNumber && (!qrData || !cleanResidenceValue(qrData.address))) {
                        const idIndex = qrFields.findIndex(value => value.replace(/\D/g, '') === qrIdNumber);
                        const afterId = idIndex >= 0 ? qrFields.slice(idIndex + 1) : [];
                        const nameIndex = afterId.findIndex(value => looksLikeName(value) && !qrGender(value) && !dateFromQr(value));
                        const name = nameIndex >= 0 ? stripQrFieldLabels(afterId[nameIndex]) : '';
                        const afterName = nameIndex >= 0 ? afterId.slice(nameIndex + 1) : [];
                        const dobIndex = afterName.findIndex(value => !!dateFromQr(value));
                        const dob = dobIndex >= 0 ? dateFromQr(afterName[dobIndex]) : '';
                        const afterDob = dobIndex >= 0 ? afterName.slice(dobIndex + 1) : [];
                        const genderIndex = afterDob.findIndex(value => !!qrGender(value));
                        const gender = genderIndex >= 0 ? qrGender(afterDob[genderIndex]) : '';
                        const afterGender = genderIndex >= 0 ? afterDob.slice(genderIndex + 1) : [];
                        const addressIndex = afterGender.findIndex(value => cleanResidenceValue(value).length >= 8 && looksLikeName(value) && !dateFromQr(value) && !qrGender(value));
                        const address = addressIndex >= 0 ? cleanResidenceValue(afterGender[addressIndex]) : '';
                        const laterDates = afterGender.slice(Math.max(0, addressIndex + 1)).map(dateFromQr).filter(Boolean);
                        const issueDate = laterDates.length ? laterDates[laterDates.length - 1] : '';
                        if (name && dob && gender)
                            qrData = {
                                id: qrData?.id || qrIdNumber,
                                name: qrData?.name || name,
                                dob: qrData?.dob || dob,
                                gender: qrData?.gender || gender,
                                address: cleanResidenceValue(qrData?.address || '') || address,
                                issueDate: qrData?.issueDate || issueDate
                            };
                    }
                    if (qrData) {
                        qrData = { ...qrData, name: stripQrFieldLabels(qrData.name), address: cleanResidenceValue(qrData.address) };
                        fillFields({ tenant_id_number: qrData.id, tenant: qrData.name, birth_date: qrData.dob, tenant_gender: qrData.gender, tenant_address: qrData.address, tenant_id_issue_date: qrData.issueDate }, 'qr');
                    }
                }
                if (!window.Tesseract)
                    throw new Error('chưa tải được bộ OCR');
                for (let i = 0; i < pixels.data.length; i += 4) {
                    const gray = .299 * pixels.data[i] + .587 * pixels.data[i + 1] + .114 * pixels.data[i + 2];
                    const contrast = Math.max(0, Math.min(255, (gray - 128) * 1.35 + 128));
                    pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = contrast;
                }
                context.putImageData(pixels, 0, 0);
                let ocrCanvas = canvas;
                let ocr = await window.Tesseract.recognize(ocrCanvas, 'vie+eng');
                let raw = String(ocr.data.text || '').replace(/\r/g, '');
                const hasSideText = (text) => { const normalized = text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase(); return side === 'back' ? /(ngay|date|month|year|personal identification|canh sat|bo cong an|cuc truong|administrative)/i.test(normalized) : /(ho va ten|full name|nationality|quoc tich|identity card|personal identification|date of birth)/i.test(normalized); };
                const hasIssueDate = (text) => /\b(?:\d{1,2}[/. -]\d{1,2}[/. -]\d{4}|\d{4}[/. -]\d{1,2}[/. -]\d{1,2})\b/.test(text);
                if (!hasSideText(raw) || (side === 'back' && !hasIssueDate(raw)))
                    for (const angle of [90, 270, 180]) {
                        const rotated = document.createElement('canvas');
                        const sideways = angle === 90 || angle === 270;
                        rotated.width = sideways ? canvas.height : canvas.width;
                        rotated.height = sideways ? canvas.width : canvas.height;
                        const rotateContext = rotated.getContext('2d');
                        rotateContext.translate(rotated.width / 2, rotated.height / 2);
                        rotateContext.rotate(angle * Math.PI / 180);
                        rotateContext.drawImage(canvas, -canvas.width / 2, -canvas.height / 2);
                        const attempt = await window.Tesseract.recognize(rotated, 'vie+eng');
                        const attemptText = String(attempt.data.text || '').replace(/\r/g, '');
                        const score = Number(attempt.data.confidence || 0) + (hasSideText(attemptText) ? 100 : 0) + (hasIssueDate(attemptText) ? 150 : 0);
                        const currentScore = Number(ocr.data.confidence || 0) + (hasSideText(raw) ? 100 : 0) + (hasIssueDate(raw) ? 150 : 0);
                        if (score > currentScore) {
                            ocr = attempt;
                            raw = attemptText;
                            ocrCanvas = rotated;
                        }
                        if (side === 'front' ? hasSideText(raw) : hasSideText(raw) && hasIssueDate(raw))
                            break;
                    }
                // The issue date and issuing authority are printed in a small block on
                // the reverse. OCR over the whole card can lose that block to the
                // fingerprint/security pattern, so OCR focused crops as well.
                if (side === 'back') {
                    const crops = [[.03, .02, .70, .55], [.03, .02, .88, .70], [0, 0, 1, .72]];
                    const scoreBack = (text, confidence) => { const normalized = text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); return confidence + (hasIssueDate(text) ? 180 : 0) + (/ngay.{0,12}(thang|date)|date.{0,12}(month|year)/i.test(normalized) ? 80 : 0) + (/cuc truong|quan ly hanh chinh|issuing authority|director general/i.test(normalized) ? 100 : 0); };
                    let bestScore = scoreBack(raw, Number(ocr.data.confidence || 0));
                    for (const [x, y, w, h] of crops) {
                        const crop = document.createElement('canvas');
                        crop.width = Math.max(1, Math.round(canvas.width * w));
                        crop.height = Math.max(1, Math.round(canvas.height * h));
                        crop.getContext('2d').drawImage(canvas, Math.round(canvas.width * x), Math.round(canvas.height * y), crop.width, crop.height, 0, 0, crop.width, crop.height);
                        const enlarged = document.createElement('canvas');
                        const scale = Math.min(2, 2600 / Math.max(crop.width, crop.height));
                        enlarged.width = Math.round(crop.width * scale);
                        enlarged.height = Math.round(crop.height * scale);
                        enlarged.getContext('2d').drawImage(crop, 0, 0, enlarged.width, enlarged.height);
                        const attempt = await window.Tesseract.recognize(enlarged, 'vie+eng');
                        const attemptText = String(attempt.data.text || '').replace(/\r/g, '');
                        const candidateScore = scoreBack(attemptText, Number(attempt.data.confidence || 0));
                        if (candidateScore > bestScore) {
                            bestScore = candidateScore;
                            ocr = attempt;
                            raw = attemptText;
                            ocrCanvas = enlarged;
                        }
                    }
                }
                let lines = raw.split('\n').map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
                const fold = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLocaleLowerCase('vi');
                const unaccent = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D');
                const allLabels = ['Họ và tên', 'Full name', 'Name', 'Ngày sinh', 'Date of birth', 'Sinh /', 'Birth', 'Số định danh cá nhân', 'Số CCCD', 'Số/No', 'Identity card No', 'Personal identification', 'Giới tính', 'Gender', 'Sex', 'Quốc tịch', 'Nationality', 'Quê quán', 'Place of origin', 'Nơi thường trú', 'Nơi cư trú', 'Place of residence', 'Permanent address', 'Ngày cấp', 'Ngày tháng năm cấp', 'Ngày, tháng, năm cấp', 'Date of issue', 'Date issued', 'Nơi cấp', 'Place of issue'];
                const hasLabel = (line, labels) => labels.some(label => {
                    const normalized = fold(label);
                    const text = fold(line);
                    return normalized === 'name' || normalized === 'birth' ? new RegExp(`(?:^|[^a-z])${normalized}(?=$|[^a-z])`, 'i').test(text) : text.includes(normalized);
                });
                const cleanValue = (value, kind = 'text') => {
                    let clean = value.replace(/\u00a0/g, ' ').replace(/^[\s=~`|/:;,.!?•_\-–—]+/g, '').replace(/[\s=~`|;]+$/g, '').replace(/\s+/g, ' ').trim();
                    clean = clean.replace(/^(?:họ và tên|full\s*name|name|ngày sinh|date of birth|số định danh cá nhân|personal identification|identity card no|nơi thường trú|nơi cư trú|place of residence|permanent address|ngày cấp|date of issue|nơi cấp|place of issue|quốc tịch|nationality)\s*[:：-]?\s*/i, '');
                    if (kind === 'name') {
                        // A stray OCR fragment before a separator is not part of a name.
                        clean = clean.replace(/^.*[>»]\s*(?=[A-ZÀ-ỴĐ])/u, '');
                        clean = clean.replace(/^(?:ole|ol[eé]|ale|full|name)\s+(?=[A-ZÀ-ỴĐ])/i, '');
                        clean = clean.replace(/^[^A-Za-zÀ-ỹĐđ]+/u, '').replace(/[^A-Za-zÀ-ỹĐđ'’ -]+$/u, '').trim();
                        clean = clean.replace(/^([A-ZÀ-ỴĐ])\s+(?=[A-ZÀ-ỴĐ]{2,}\b)/u, '$1');
                        clean = clean.replace(/^(?:[a-z]{1,3})\s+(?=[A-ZÀ-ỴĐ][A-ZÀ-ỴĐ'’ -]{5,}$)/u, '');
                    }
                    return clean;
                };
                const fieldValue = (labels, kind = 'text') => {
                    const at = lines.findIndex(line => hasLabel(line, labels));
                    if (at < 0)
                        return '';
                    const aliases = [...new Set([...labels, ...labels.map(unaccent)])].sort((a, b) => b.length - a.length).map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
                    const tail = lines[at].replace(new RegExp(`^.*?(?:${aliases})\\s*[:：/|—-]?\\s*`, 'i'), '');
                    const nextLabels = [...new Set([...allLabels, ...allLabels.map(unaccent)])].sort((a, b) => b.length - a.length).map(x => {
                        const escaped = x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
                        return ['name', 'birth'].includes(fold(x)) ? `(?:^|[^a-z])${escaped}(?=$|[^a-z])` : escaped;
                    }).join('|');
                    const sameLineTail = tail;
                    const suffixPattern = kind === 'name' ? /\s+(?:sinh\s*[/|]|date of birth|ngày sinh|birth)(?=$|\s|[:：/|])/i : null;
                    const suffixMatch = suffixPattern?.exec(sameLineTail);
                    const nextLabelMatch = new RegExp(`(?:${nextLabels})`, 'i').exec(sameLineTail);
                    const cutIndex = Math.min(suffixMatch?.index ?? Infinity, nextLabelMatch?.index ?? Infinity);
                    const sameLine = cleanValue(Number.isFinite(cutIndex) ? sameLineTail.slice(0, cutIndex) : sameLineTail, kind);
                    const next = [];
                    for (const line of lines.slice(at + 1, at + 4)) {
                        if (hasLabel(line, allLabels))
                            break;
                        next.push(line);
                    }
                    if (kind === 'name') {
                        const candidates = [sameLine, ...next].map(value => cleanValue(value, 'name'));
                        return candidates.find(value => value.split(/\s+/).filter(word => /[A-Za-zÀ-ỹĐđ]/u.test(word)).length >= 2) || '';
                    }
                    return cleanValue([sameLine, ...next].filter(value => value.length > 2).join(' '), kind);
                };
                const idLabels = ['Số định danh cá nhân', 'Số CCCD', 'Số/ No', 'Số/No', 'Số / No', 'Số / No.', 'No:', 'No.', 'Identity card No', 'Personal identification'];
                const idText = fieldValue(idLabels, 'text');
                const idLabelIndex = lines.findIndex(line => /(?:so\s*\/\s*no|so\s+no|(?:^|\s)no\s*[:.]|identity card no|personal identification)/i.test(fold(line)));
                const idLabelContext = idLabelIndex >= 0 ? lines.slice(idLabelIndex, idLabelIndex + 3).map((line, index) => index === 0 ? line.replace(/.*?(?:s[oóố]\s*\/\s*n[o0]|s[oóố]\s+n[o0]|n[o0]\s*[:.]?)\s*[:：.]?\s*/iu, '') : line).join(' ') : '';
                const normalizeOcrId = (value) => { const matches = [...value.toUpperCase().matchAll(/(?:^|[^0-9OQILSBZ|])((?:[0-9OQILSBZ|][\s.-]*){11}[0-9OQILSBZ|])(?=$|[^0-9OQILSBZ|])/g)]; return matches.map(match => match[1].replace(/[\s.-]/g, '').replace(/[OQ]/g, '0').replace(/[IL|]/g, '1').replace(/S/g, '5').replace(/B/g, '8').replace(/Z/g, '2')).find(candidate => /^\d{12}$/.test(candidate)) || ''; };
                let idFromContext = [idText, idLabelContext].map(normalizeOcrId).find(value => /^\d{12}$/.test(value)) || '';
                let idOcrWarning = '';
                if (side === 'front' && !qrIdNumber) {
                    const crops = [[.28, .12, .72, .48], [.22, .04, .78, .62]];
                    const focusedIds = [];
                    for (const [x, y, w, h] of crops) {
                        const crop = document.createElement('canvas');
                        crop.width = Math.max(1, Math.round(ocrCanvas.width * w));
                        crop.height = Math.max(1, Math.round(ocrCanvas.height * h));
                        crop.getContext('2d').drawImage(ocrCanvas, Math.round(ocrCanvas.width * x), Math.round(ocrCanvas.height * y), crop.width, crop.height, 0, 0, crop.width, crop.height);
                        const scale = Math.min(3, 2400 / Math.max(crop.width, crop.height));
                        const enlarged = document.createElement('canvas');
                        enlarged.width = Math.round(crop.width * scale);
                        enlarged.height = Math.round(crop.height * scale);
                        enlarged.getContext('2d').drawImage(crop, 0, 0, enlarged.width, enlarged.height);
                        const attempt = await window.Tesseract.recognize(enlarged, 'eng', { tessedit_char_whitelist: '0123456789', tessedit_pageseg_mode: 7 });
                        const numericCandidates = String(attempt.data.text || '').match(/\b(?:\d[\s.-]*){11}\d\b/g) || [];
                        for (const candidate of numericCandidates) {
                            const digits = candidate.replace(/\D/g, '');
                            if (/^\d{12}$/.test(digits))
                                focusedIds.push(digits);
                        }
                    }
                    const distinctFocusedIds = [...new Set(focusedIds)];
                    const focusedId = distinctFocusedIds.length === 1 ? distinctFocusedIds[0] : distinctFocusedIds.includes(idFromContext) ? idFromContext : '';
                    if (focusedId) {
                        if (distinctFocusedIds.length > 1)
                            idOcrWarning = 'Các lượt OCR vùng số không thống nhất; đã ưu tiên kết quả trùng với OCR toàn ảnh. Hãy đối chiếu kỹ với thẻ gốc.';
                        else if (idFromContext && idFromContext !== focusedId)
                            idOcrWarning = 'Kết quả OCR toàn ảnh và vùng số phóng to khác nhau; đã ưu tiên vùng số. Hãy đối chiếu kỹ với thẻ gốc.';
                        idFromContext = focusedId;
                    }
                    else if (distinctFocusedIds.length > 1) {
                        idFromContext = '';
                        idOcrWarning = 'Các lượt OCR vùng số không thống nhất; chưa tự điền số CCCD để tránh lưu sai. Hãy nhập và đối chiếu thủ công với thẻ gốc.';
                    }
                }
                const id = idFromContext;
                const mrzRows = lines.map(line => line.toUpperCase().replace(/[^A-Z0-9<]/g, ''));
                const mrzCheckDigit = (value) => { const weights = [7, 3, 1]; let sum = 0; for (let i = 0; i < value.length; i++) {
                    const ch = value[i];
                    const n = ch === '<' ? 0 : /\d/.test(ch) ? Number(ch) : ch.charCodeAt(0) - 55;
                    sum += n * weights[i % 3];
                } return sum % 10; };
                const mrzNumberMatch = mrzRows.map(row => row.match(/[I1]DVNM([0-9OQILSBZ]{12})([0-9])/)).find(Boolean);
                const mrzNameRow = mrzRows.find(row => /^[A-Z<]{3,}<<[A-Z<]{2,}$/.test(row) && !row.startsWith('IDVNM')) || '';
                const mrzName = mrzNameRow.replace(/<+/g, ' ').replace(/\s+/g, ' ').trim();
                const mrzNumberCandidate = mrzNumberMatch?.[1].replace(/[OQ]/g, '0').replace(/[IL]/g, '1').replace(/S/g, '5').replace(/B/g, '8').replace(/Z/g, '2') || '';
                const mrzId = mrzNumberMatch && /^\d{12}$/.test(mrzNumberCandidate) && mrzCheckDigit(mrzNumberCandidate) === Number(mrzNumberMatch[2]) ? mrzNumberCandidate : '';
                const mrzBirthMatch = mrzRows.map(row => row.match(/(\d{6})(\d)([MF])(\d{6})(\d)/)).find(Boolean);
                let mrzDob = '';
                let mrzGender = '';
                if (mrzId && mrzBirthMatch && mrzCheckDigit(mrzBirthMatch[1]) === Number(mrzBirthMatch[2])) {
                    const code = Number(mrzId[3]);
                    const expectedYear = 1900 + Math.floor(code / 2) * 100 + Number(mrzId.slice(4, 6));
                    const yy = Number(mrzBirthMatch[1].slice(0, 2));
                    const month = Number(mrzBirthMatch[1].slice(2, 4));
                    const day = Number(mrzBirthMatch[1].slice(4, 6));
                    const year = Math.floor(expectedYear / 100) * 100 + yy;
                    const validDate = new Date(year, month - 1, day);
                    if (year === expectedYear && validDate.getFullYear() === year && validDate.getMonth() === month - 1 && validDate.getDate() === day)
                        mrzDob = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
                    mrzGender = mrzBirthMatch[3] === 'M' ? 'Nam' : 'Nữ';
                }
                const dateValue = (labels, exclude = '') => {
                    const at = lines.findIndex(line => hasLabel(line, labels) && !/(het han|expiry|expiration|valid until)/i.test(fold(line)));
                    if (at < 0)
                        return '';
                    const datePattern = /\b(\d{1,2})[/. -](\d{1,2})[/. -](\d{4})\b/g;
                    const text = lines.slice(at, at + 3).join(' ');
                    for (const m of text.matchAll(datePattern)) {
                        const iso = `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`;
                        if (iso !== exclude)
                            return iso;
                    }
                    return '';
                };
                let name = fieldValue(['Họ và tên', 'Full name', 'Name'], 'name') || mrzName;
                // Always run Vietnamese-only OCR for the name: one correctly accented token
                // must not hide missing diacritics in the remaining tokens.
                const bilingualConfidence = Number(ocr.data.confidence || 0);
                const bilingualLines = lines;
                const vietnameseOcr = await window.Tesseract.recognize(ocrCanvas, 'vie');
                lines = String(vietnameseOcr.data.text || '').replace(/\r/g, '').split('\n').map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
                const vietnameseName = fieldValue(['Họ và tên', 'Full name', 'Name'], 'name');
                const vietnameseAddress = cleanResidenceValue(fieldValue(['Nơi thường trú', 'Nơi cư trú', 'Place of residence', 'Permanent address']));
                lines = bilingualLines;
                const vietnameseNameConfidence = Number(vietnameseOcr.data.confidence || 0);
                const accentCount = (value) => ((value.match(/[À-ỹĐđ]/g) || []).length);
                if (vietnameseName && (accentCount(vietnameseName) > accentCount(name) || (vietnameseNameConfidence >= bilingualConfidence - 12 && accentCount(vietnameseName) === accentCount(name))))
                    name = vietnameseName;
                let nameOcrWarning = '';
                if (side === 'front') {
                    try {
                        const crop = document.createElement('canvas');
                        crop.width = Math.max(1, Math.round(ocrCanvas.width * .78));
                        crop.height = Math.max(1, Math.round(ocrCanvas.height * .64));
                        crop.getContext('2d').drawImage(ocrCanvas, Math.round(ocrCanvas.width * .22), Math.round(ocrCanvas.height * .08), crop.width, crop.height, 0, 0, crop.width, crop.height);
                        const scale = Math.min(3, 2600 / Math.max(crop.width, crop.height));
                        const enlarged = document.createElement('canvas');
                        enlarged.width = Math.round(crop.width * scale);
                        enlarged.height = Math.round(crop.height * scale);
                        enlarged.getContext('2d').drawImage(crop, 0, 0, enlarged.width, enlarged.height);
                        const focusedOcr = await window.Tesseract.recognize(enlarged, 'vie', { tessedit_pageseg_mode: 6 });
                        const beforeLines = lines;
                        lines = String(focusedOcr.data.text || '').replace(/\r/g, '').split('\n').map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
                        let focusedName = fieldValue(['Họ và tên', 'Full name', 'Name'], 'name');
                        lines = beforeLines;
                        if (!focusedName || accentCount(focusedName) <= accentCount(name)) {
                            const context = enlarged.getContext('2d', { willReadFrequently: true });
                            const pixels = context.getImageData(0, 0, enlarged.width, enlarged.height);
                            for (let i = 0; i < pixels.data.length; i += 4) {
                                const gray = .299 * pixels.data[i] + .587 * pixels.data[i + 1] + .114 * pixels.data[i + 2];
                                const bit = gray > 170 ? 255 : 0;
                                pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = bit;
                            }
                            context.putImageData(pixels, 0, 0);
                            const thresholdOcr = await window.Tesseract.recognize(enlarged, 'vie', { tessedit_pageseg_mode: 6 });
                            let thresholdName = '';
                            try {
                                lines = String(thresholdOcr.data.text || '').replace(/\r/g, '').split('\n').map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
                                thresholdName = fieldValue(['Họ và tên', 'Full name', 'Name'], 'name');
                            }
                            finally {
                                lines = beforeLines;
                            }
                            if (thresholdName && accentCount(thresholdName) > accentCount(name))
                                focusedName = thresholdName;
                        }
                        if (focusedName && accentCount(focusedName) > accentCount(name))
                            name = focusedName;
                    }
                    catch (err) {
                        nameOcrWarning = `Không hoàn tất lượt OCR phóng to tên (${err.message || 'lỗi nhận dạng'}); đang dùng kết quả trước đó, hãy đối chiếu với thẻ gốc.`;
                    }
                }
                const dob = qrData?.dob || mrzDob || dateValue(['Ngày sinh', 'Date of birth']);
                const backIssueDate = side === 'back' ? (() => { for (const line of lines) {
                    if (/het han|expiry|expiration|valid until|date of birth|ngay sinh/i.test(fold(line)))
                        continue;
                    const match = line.match(/\b(\d{1,2})[/. -](\d{1,2})[/. -](\d{4})\b/);
                    if (!match)
                        continue;
                    const iso = `${match[3]}-${match[2].padStart(2, '0')}-${match[1].padStart(2, '0')}`;
                    if (iso !== dob)
                        return iso;
                } return ''; })() : '';
                const issueDate = qrData?.issueDate || dateValue(['Ngày, tháng, năm cấp', 'Ngày tháng năm cấp', 'Ngày cấp', 'Date of issue', 'Date issued', 'Ngày, tháng, năm', 'Date, month, year'], dob) || backIssueDate;
                const bilingualAddress = cleanResidenceValue(fieldValue(['Nơi thường trú', 'Nơi cư trú', 'Place of residence', 'Permanent address']));
                let address = [bilingualAddress, vietnameseAddress].filter(Boolean).sort((a, b) => b.length - a.length)[0] || '';
                let addressOcrWarning = '';
                if (side === 'front' && !qrData?.address && address.length < 30) {
                    try {
                        const crop = document.createElement('canvas');
                        crop.width = Math.max(1, Math.round(ocrCanvas.width * .76));
                        crop.height = Math.max(1, Math.round(ocrCanvas.height * .64));
                        crop.getContext('2d').drawImage(ocrCanvas, Math.round(ocrCanvas.width * .24), Math.round(ocrCanvas.height * .34), crop.width, crop.height, 0, 0, crop.width, crop.height);
                        const scale = Math.min(3, 2600 / Math.max(crop.width, crop.height));
                        const enlarged = document.createElement('canvas');
                        enlarged.width = Math.round(crop.width * scale);
                        enlarged.height = Math.round(crop.height * scale);
                        enlarged.getContext('2d').drawImage(crop, 0, 0, enlarged.width, enlarged.height);
                        const addressOcr = await window.Tesseract.recognize(enlarged, 'vie', { tessedit_pageseg_mode: 6 });
                        const beforeLines = lines;
                        lines = String(addressOcr.data.text || '').replace(/\r/g, '').split('\n').map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
                        const focusedAddress = cleanResidenceValue(fieldValue(['Nơi thường trú', 'Nơi cư trú', 'Place of residence', 'Permanent address']));
                        lines = beforeLines;
                        if (focusedAddress.length > address.length)
                            address = focusedAddress;
                    }
                    catch (err) {
                        addressOcrWarning = `Không hoàn tất lượt OCR phóng to địa chỉ (${err.message || 'lỗi nhận dạng'}); hãy nhập và đối chiếu thủ công.`;
                    }
                }
                const authorityLine = lines.find(line => /cuc truong|quan ly hanh chinh|issuing authority|director general/i.test(fold(line))) || '';
                const issuePlace = fieldValue(['Nơi cấp', 'Place of issue']) || (/canh sat|police/i.test(fold(authorityLine)) && /quan ly hanh chinh|administrative/i.test(fold(authorityLine)) ? 'Cục Cảnh sát quản lý hành chính về trật tự xã hội' : '');
                const genderRaw = fieldValue(['Giới tính', 'Sex']).replace(/(?:quốc\s*tịch|nationality)[\s\S]*$/i, '').replace(/[\\/:;|]+/g, ' ').trim();
                const genderFold = fold(genderRaw);
                const gender = /\bnu\b|female/.test(genderFold) ? 'Nữ' : /\bnam\b|male/.test(genderFold) ? 'Nam' : mrzGender || genderRaw;
                const nationalityText = fieldValue(['Quốc tịch', 'Nationality']) || lines.find(line => /quoc\s*tich|nationality/i.test(fold(line))) || '';
                const nationalityTail = nationalityText.match(/(?:quốc\s*tịch|nationality)\s*[:：/|\\-]*\s*(.+)$/iu)?.[1] || nationalityText;
                let nationality = nationalityTail.replace(/^(?:quốc\s*tịch|nationality)\s*[:：-]?\s*/iu, '').replace(/^[\s\\/:;|]+/g, '').trim();
                if (fold(nationality).replace(/[^a-z]/g, '') === 'vietnam')
                    nationality = 'Việt Nam';
                if (qrData) {
                    const qrName = stripQrFieldLabels(qrData.name);
                    const normalizedName = (value) => fold(value).replace(/[^a-z0-9]+/g, ' ').trim();
                    const sameNameIgnoringMarks = !!qrName && !!name && normalizedName(qrName) === normalizedName(name);
                    name = sameNameIgnoringMarks && accentCount(name) > accentCount(qrName) ? name : qrName || name;
                }
                // On the front, take the number from the QR or the printed “Số/No:”
                // field. MRZ digit sequences are not a trusted source for this field.
                const verifiedId = qrData?.id || qrIdNumber || (/^\d{12}$/.test(id) ? id : '');
                const extracted = { tenant: name, birth_date: dob, tenant_id_number: verifiedId, tenant_gender: qrData?.gender || mrzGender || gender, tenant_nationality: nationality, tenant_address: qrData?.address || address, tenant_id_issue_date: issueDate, tenant_id_issue_place: issuePlace };
                const qrConfirmedFields = qrData ? { birth_date: qrData.dob, tenant_id_number: qrData.id, tenant_gender: qrData.gender, tenant_address: qrData.address, tenant_id_issue_date: qrData.issueDate } : {};
                const payload = side === 'back' ? { tenant_id_issue_date: issueDate, tenant_id_issue_place: issuePlace } : qrData ? Object.fromEntries(Object.entries(extracted).filter(([key]) => key === 'tenant' ? qrData.name !== name : !qrConfirmedFields[key])) : extracted;
                fillFields(payload, side === 'back' ? 'ocr' : mrzId ? 'mrz' : 'ocr', [idOcrWarning, nameOcrWarning, addressOcrWarning].filter(Boolean));
            }
        }
        catch (err) {
            setIdScanStatus(qrIdNumber ? 'Đã đọc và điền số CCCD từ QR mặt trước; phần OCR bổ sung không chạy được. Hãy kiểm tra các trường còn thiếu và đối chiếu thẻ gốc.' : `Không đọc được ảnh: ${err.message || 'lỗi OCR'}. Bạn có thể nhập thủ công.`);
        }
    };
    if (!user)
        return React.createElement("main", { className: "min-h-screen bg-[#F8FAFC] p-6" },
            React.createElement("div", { className: "mx-auto mt-20 max-w-md rounded-xl border border-slate-200 bg-white p-8" },
                React.createElement("p", { className: "text-xs font-semibold tracking-widest text-slate-500" }, "C\u1ED4NG QU\u1EA2N L\u00DD"),
                React.createElement("h1", { className: "my-3 text-2xl font-bold" }, setupMode ? 'Tạo admin lần đầu' : 'Chủ trọ đăng nhập'),
                setupMode ? React.createElement("form", { onSubmit: async (e) => { e.preventDefault(); setSetupError(''); setSetupMessage(''); const fd = new FormData(e.currentTarget); const password = String(fd.get('password') || ''); if (password !== String(fd.get('confirm_password') || '')) {
                        setSetupError('Mật khẩu xác nhận không khớp.');
                        return;
                    } try {
                        await api('/api/setup-admin', { username: fd.get('username'), password });
                        setAdminConfigured(true);
                        setSetupMode(false);
                        setSetupMessage('Đã tạo admin. Đăng nhập bằng tên và mật khẩu vừa đặt.');
                    }
                    catch (err) {
                        setSetupError(err.message);
                    } } },
                    React.createElement("p", { className: "text-sm text-slate-600" }, "Ch\u1EC9 t\u1EA1o \u0111\u01B0\u1EE3c khi database ch\u01B0a c\u00F3 t\u00E0i kho\u1EA3n admin. M\u1EADt kh\u1EA9u t\u1ED1i thi\u1EC3u 10 k\u00FD t\u1EF1."),
                    React.createElement("label", { className: "mt-4 block" },
                        "T\u00EAn \u0111\u0103ng nh\u1EADp",
                        React.createElement("input", { name: "username", required: true, minLength: 3, autoComplete: "username", className: "mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3" })),
                    React.createElement("label", { className: "mt-4 block" },
                        "M\u1EADt kh\u1EA9u",
                        React.createElement("input", { name: "password", type: "password", required: true, minLength: 10, autoComplete: "new-password", className: "mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3" })),
                    React.createElement("label", { className: "mt-4 block" },
                        "Nh\u1EADp l\u1EA1i m\u1EADt kh\u1EA9u",
                        React.createElement("input", { name: "confirm_password", type: "password", required: true, minLength: 10, autoComplete: "new-password", className: "mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3" })),
                    setupError && React.createElement("p", { role: "alert", className: "mt-3 text-sm text-red-700" }, setupError),
                    React.createElement("button", { className: "mt-4 min-h-11 w-full rounded-lg bg-teal-600 font-semibold text-white" }, "T\u1EA1o t\u00E0i kho\u1EA3n admin"),
                    React.createElement("button", { type: "button", onClick: () => { setSetupMode(false); setSetupError(''); }, className: "mt-3 min-h-11 w-full rounded-lg border border-slate-200" }, "Quay l\u1EA1i \u0111\u0103ng nh\u1EADp")) : React.createElement(React.Fragment, null,
                    React.createElement("form", { onSubmit: async (e) => { e.preventDefault(); setLoginError(''); setSetupMessage(''); const fd = new FormData(e.currentTarget); try {
                            const result = await api('/api/login', { username: fd.get('username'), password: fd.get('password') });
                            if (result.role !== 'admin')
                                throw new Error('Chỉ tài khoản chủ trọ được đăng nhập');
                            localStorage.setItem('tronha-admin-token', result.token);
                            setToken(result.token);
                            await refresh(result.token);
                        }
                        catch (err) {
                            setLoginError(err.message);
                        } } },
                        React.createElement("label", { className: "mt-4 block" },
                            "T\u00EAn \u0111\u0103ng nh\u1EADp",
                            React.createElement("input", { name: "username", required: true, autoComplete: "username", className: "mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3" })),
                        React.createElement("label", { className: "mt-4 block" },
                            "M\u1EADt kh\u1EA9u",
                            React.createElement("input", { name: "password", type: "password", required: true, autoComplete: "current-password", className: "mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3" })),
                        loginError && React.createElement("p", { role: "alert", className: "mt-3 text-sm text-red-700" }, loginError),
                        setupMessage && React.createElement("p", { role: "status", className: "mt-3 text-sm text-emerald-700" }, setupMessage),
                        React.createElement("button", { className: "mt-4 min-h-11 w-full rounded-lg bg-teal-600 font-semibold text-white" }, "\u0110\u0103ng nh\u1EADp")),
                    !adminConfigured && React.createElement("button", { type: "button", onClick: () => { setSetupMode(true); setLoginError(''); setSetupMessage(''); }, className: "mt-4 min-h-11 w-full rounded-lg border border-teal-200 bg-teal-50 font-semibold text-teal-800" }, "T\u1EA1o admin l\u1EA7n \u0111\u1EA7u"))));
    function download(text, name, type = 'text/plain') { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); URL.revokeObjectURL(a.href); }
    return React.createElement("div", { className: "min-h-screen bg-[#F8FAFC] text-sm text-slate-800" },
        React.createElement("aside", { className: "fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-slate-200 bg-white lg:flex" },
            React.createElement("a", { href: "#", onClick: e => { e.preventDefault(); navigate('overview'); }, className: "flex h-20 items-center gap-2.5 px-6" },
                React.createElement("span", { className: "flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white" },
                    React.createElement(Icon, { name: "home", size: 24 })),
                React.createElement("span", { className: "text-lg font-bold tracking-tight text-slate-900" }, "Nh\u00E0 tr\u1ECD An Nhi\u00EAn")),
            React.createElement("div", { className: "mx-4 mt-4 flex items-center gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3" },
                React.createElement("div", { className: "flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-teal-700" },
                    React.createElement(Icon, { name: "home" })),
                React.createElement("div", { className: "flex-1" },
                    React.createElement("p", { className: "font-semibold" }, "Nh\u00E0 tr\u1ECD An Nhi\u00EAn"),
                    React.createElement("p", { className: "mt-0.5 text-xs text-slate-500" },
                        rooms.length,
                        " ph\u00F2ng"))),
            React.createElement("p", { className: "px-6 pb-3 pt-8 text-xs font-semibold tracking-widest text-slate-500" }, "QU\u1EA2N L\u00DD NH\u00C0 TR\u1ECC"),
            React.createElement("nav", { className: "space-y-1 px-3" }, nav.map(n => React.createElement("button", { key: n.page, onClick: () => navigate(n.page), className: `flex min-h-12 w-full items-center gap-3 rounded-lg px-3 text-left text-sm ${page === n.page ? 'bg-teal-50 font-semibold text-teal-700' : 'text-slate-600 hover:bg-slate-50'}` },
                React.createElement(Icon, { name: n.icon }),
                React.createElement("span", { className: "flex-1" }, n.label)))),
            React.createElement("div", { className: "mt-auto p-4" },
                React.createElement("div", { className: "rounded-xl bg-teal-50 p-4" },
                    React.createElement("span", { className: "text-lg text-teal-700" }, "\u2727"),
                    React.createElement("p", { className: "mt-2 font-semibold text-teal-900" }, "Qu\u1EA3n l\u00FD nh\u1EB9 nh\u00E0ng h\u01A1n"),
                    React.createElement("p", { className: "mt-1 text-xs leading-5 text-teal-800" }, "M\u1ECDi th\u00F4ng tin nh\u00E0 tr\u1ECD, g\u1ECDn g\u00E0ng trong m\u1ED9t n\u01A1i."),
                    React.createElement("button", { onClick: () => setModal('help'), className: "mt-3 flex min-h-11 items-center gap-2 text-sm font-semibold text-teal-700" },
                        "Trung t\u00E2m h\u1ED7 tr\u1EE3 ",
                        React.createElement(Icon, { name: "arrow", size: 16 }))),
                React.createElement("div", { className: "mt-5 flex items-center gap-2 px-2 text-xs text-slate-500" },
                    React.createElement("span", { className: "h-2 w-2 rounded-full bg-emerald-500" }),
                    " \u0110ang ho\u1EA1t \u0111\u1ED9ng"))),
        React.createElement("div", { className: "lg:ml-60" },
            React.createElement("header", { className: "flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-5 lg:px-8" },
                React.createElement("div", { className: "flex items-center gap-3 text-slate-500" },
                    React.createElement("span", { className: "hidden sm:inline" }, "Kh\u00F4ng gian l\u00E0m vi\u1EC7c"),
                    React.createElement(Icon, { name: "chevron", size: 14 }),
                    React.createElement("span", { className: "font-medium text-slate-700" }, 'Nhà trọ An Nhiên')),
                React.createElement("div", { className: "flex items-center gap-4" },
                    React.createElement("div", { className: "relative hidden xl:block" },
                        React.createElement(Icon, { name: "search", size: 17, className: "absolute left-3 top-3 text-slate-400" }),
                        React.createElement("input", { "aria-label": "T\u00ECm ph\u00F2ng, kh\u00E1ch thu\u00EA", value: search, onChange: e => setSearch(e.target.value), placeholder: "T\u00ECm ph\u00F2ng, kh\u00E1ch thu\u00EA...", className: "h-10 w-60 rounded-lg bg-slate-50 pl-10 pr-3 text-sm" })),
                    React.createElement("button", { "aria-label": "L\u00E0m m\u1EDBi d\u1EEF li\u1EC7u", onClick: () => refresh().catch(e => notify(e.message)), className: "relative flex h-11 w-11 items-center justify-center text-slate-500" }, "\u21BB"),
                    React.createElement("div", { className: "h-7 w-px bg-slate-200" }),
                    React.createElement("button", { onClick: () => { localStorage.removeItem('tronha-admin-token'); setToken(''); setUser(null); }, className: "flex items-center gap-3 text-left" },
                        React.createElement("span", { className: "flex h-9 w-9 items-center justify-center rounded-full bg-[#e9dfd0] font-semibold text-[#74583f]" }, user.name.split(' ').map((s) => s[0]).slice(-2).join('')),
                        React.createElement("span", { className: "hidden sm:block" },
                            React.createElement("span", { className: "block text-sm font-semibold" }, user.name),
                            React.createElement("span", { className: "block text-xs text-slate-500" }, "Ch\u1EE7 nh\u00E0 tr\u1ECD")),
                        React.createElement(Icon, { name: "logout", size: 14 })))),
            React.createElement("nav", { className: "flex gap-2 overflow-x-auto border-b border-slate-200 bg-white p-2 lg:hidden" }, nav.map(n => React.createElement("button", { key: n.page, onClick: () => navigate(n.page), className: `min-h-11 shrink-0 rounded-lg px-3 ${page === n.page ? 'bg-teal-50 text-teal-700' : ''}` }, n.label))),
            React.createElement("main", { className: "mx-auto max-w-[1600px] p-5 lg:p-8" },
                React.createElement("div", { className: "mb-7 flex flex-wrap items-center justify-between gap-4" },
                    React.createElement("div", null,
                        React.createElement("div", { className: "mb-2 flex items-center gap-2 text-xs font-medium text-slate-500" },
                            React.createElement("span", null, "NH\u00C0 TR\u1ECC AN NHI\u00CAN"),
                            React.createElement("span", { className: "h-1 w-1 rounded-full bg-slate-400" }),
                            React.createElement("span", null, monthLabel.toUpperCase())),
                        React.createElement("h1", { className: "text-[28px] font-bold tracking-tight text-slate-900" }, { overview: 'Tổng quan nhà trọ', rooms: 'Quản lý phòng', leads: 'Khách hỏi thuê', tenants: 'Khách thuê & CCCD', contracts: 'Hợp đồng điện tử', utilities: 'Điện nước', invoices: 'Hóa đơn', maintenance: 'Báo cáo sự cố' }[page]),
                        React.createElement("p", { className: "mt-1.5 text-slate-500" }, page === 'overview' ? 'Theo dõi tình trạng phòng và hoạt động nhà trọ.' : page === 'leads' ? 'Theo dõi khách quan tâm, lịch xem phòng và bước tiếp theo.' : page === 'utilities' ? 'Kiểm tra và phê duyệt chỉ số điện nước khách thuê đã gửi.' : page === 'invoices' ? 'Theo dõi hóa đơn, chi tiết chi phí và thanh toán.' : 'Theo dõi và quản lý thông tin nhà trọ của bạn tại một nơi.')),
                    React.createElement("div", { className: "flex gap-3" },
                        page === 'leads' && React.createElement("button", { className: primary, onClick: () => setModal('lead-create') },
                            React.createElement(Icon, { name: "plus", size: 18 }),
                            "Th\u00EAm kh\u00E1ch quan t\u00E2m"),
                        (page === 'overview' || page === 'rooms') && React.createElement(React.Fragment, null,
                            React.createElement("button", { className: secondary, onClick: () => download('Phòng,Khách thuê,Tiền thuê,Trạng thái\n' + rooms.map(r => `${r.id},${r.name},${r.rent},${r.status}`).join('\n'), 'bao-cao-phong.csv', 'text/csv;charset=utf-8') },
                                React.createElement(Icon, { name: "download", size: 17 }),
                                "Xu\u1EA5t b\u00E1o c\u00E1o"),
                            React.createElement("button", { className: primary, onClick: () => setModal('add') },
                                React.createElement(Icon, { name: "plus", size: 18 }),
                                "Th\u00EAm ph\u00F2ng")),
                        page === 'invoices' && React.createElement(React.Fragment, null,
                            React.createElement("button", { className: secondary, onClick: () => { setRatesRoomId(''); setModal('rates'); } }, "C\u1EADp nh\u1EADt \u0111\u01A1n gi\u00E1"),
                            React.createElement("button", { className: secondary, onClick: async () => { const month = prompt('Kỳ cần chốt (YYYY-MM):', monthLocal); if (!month)
                                    return; try {
                                    const preview = await api('/api/admin/close-period', { month, action: 'preview' });
                                    const total = preview.preview.reduce((s, x) => s + Number(x.total || 0), 0);
                                    if (!window.confirm(`Xem trước ${preview.count} hóa đơn, tổng ${money(total)}. Thiếu chỉ số tại ${preview.missing_rooms.length} phòng. Phát hành các hóa đơn đủ điều kiện?`))
                                        return;
                                    const r = await api('/api/admin/close-period', { month, action: 'issue' });
                                    await refresh();
                                    notify(`Đã phát hành ${r.issued.length} hóa đơn; thiếu chỉ số ở ${r.missing_rooms.length} phòng`);
                                }
                                catch (err) {
                                    notify(err.message);
                                } } }, "Ch\u1ED1t k\u1EF3 & ph\u00E1t h\u00E0nh"),
                            React.createElement("button", { className: primary, onClick: () => download('Mã hóa đơn,Phòng,Người thuê,Tháng,Hạn thanh toán,Tổng tiền,Trạng thái\n' + (overview.invoices || []).map((x) => `${x.id},${x.room_id},${x.tenant},${x.month},${x.due},${x.total},${x.status}`).join('\n'), 'hoa-don.csv', 'text/csv;charset=utf-8') },
                                React.createElement(Icon, { name: "bill", size: 18 }),
                                "Xu\u1EA5t h\u00F3a \u0111\u01A1n")))),
                (page === 'overview' || page === 'rooms') && React.createElement(React.Fragment, null,
                    page === 'overview' && React.createElement("section", { className: "mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4" }, [{ label: 'Tổng số phòng', value: rooms.length, icon: 'home', bg: 'bg-blue-50 text-blue-600', note: `${overview.buildings?.length || 0} dãy đang quản lý`, chart: [9, 15, 12, 19, 17, 24, 24], color: '#3b82f6' }, { label: 'Đang cho thuê', value: rented.length, icon: 'users', bg: 'bg-teal-50 text-teal-600', note: `${rooms.length ? Math.round(rented.length / rooms.length * 1000) / 10 : 0}% tỷ lệ lấp đầy`, chart: [8, 13, 11, 17, 15, 21, 25], color: '#0d9488' }, { label: 'Phòng trống', value: rooms.length - rented.length, icon: 'home', bg: 'bg-orange-50 text-orange-600', note: 'Sẵn sàng đón khách mới', chart: [24, 20, 22, 13, 17, 10, 10], color: '#f59e0b' }, { label: 'Doanh thu tháng này', value: revenueThisMonth.toLocaleString('vi-VN'), icon: 'bill', bg: 'bg-violet-50 text-violet-600', note: 'Tổng hóa đơn đã thanh toán', chart: [8, 13, 10, 18, 15, 22, 28], color: '#8b5cf6' }].map((k, i) => React.createElement("article", { key: k.label, className: "rounded-xl border border-slate-200 bg-white p-5" },
                        React.createElement("div", { className: "flex items-center justify-between" },
                            React.createElement("p", { className: "font-medium text-slate-500" }, k.label),
                            React.createElement("span", { className: `flex h-9 w-9 items-center justify-center rounded-lg ${k.bg}` },
                                React.createElement(Icon, { name: k.icon, size: 19 }))),
                        React.createElement("div", { className: "mt-2 flex items-baseline gap-1.5" },
                            React.createElement("strong", { className: `${i === 3 ? 'text-[27px]' : 'text-[32px]'} font-bold tracking-tight text-slate-900` }, k.value),
                            React.createElement("span", { className: "text-slate-500" }, i === 3 ? 'đ' : 'phòng')),
                        React.createElement("div", { className: "mt-3 flex items-end justify-between gap-1" },
                            React.createElement("span", { className: `text-xs ${i === 3 ? 'text-emerald-700' : 'text-slate-500'}` }, k.note),
                            React.createElement("svg", { width: "70", height: "30", viewBox: "0 0 70 30", "aria-hidden": "true" },
                                React.createElement("path", { d: `M0 ${30 - k.chart[0]} ${k.chart.map((v, j) => `L${j * 11} ${30 - v}`).join(' ')} L66 30 L0 30Z`, fill: k.color, fillOpacity: ".07" }),
                                React.createElement("polyline", { points: k.chart.map((v, j) => `${j * 11},${30 - v}`).join(' '), fill: "none", stroke: k.color, strokeWidth: "2", strokeLinejoin: "round" })))))),
                    false && React.createElement("div", { className: "mb-7 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-[#fffcf4] px-5 py-3" },
                        React.createElement("div", { className: "flex items-center gap-3" },
                            React.createElement("span", { className: "flex h-9 w-9 items-center justify-center rounded-lg bg-amber-100 text-amber-700" },
                                React.createElement(Icon, { name: "file", size: 19 })),
                            React.createElement("div", null,
                                React.createElement("p", { className: "font-semibold text-amber-950" }, "C\u00F3 2 h\u1ED3 s\u01A1 kh\u00E1ch thu\u00EA \u0111ang ch\u1EDD b\u1EA1n duy\u1EC7t"),
                                React.createElement("p", { className: "mt-0.5 text-xs text-amber-800" }, "Ki\u1EC3m tra CCCD v\u00E0 x\u00E1c minh \u0111\u1ED9 tu\u1ED5i \u0111\u1EC3 g\u1EEDi h\u1EE3p \u0111\u1ED3ng cho kh\u00E1ch thu\u00EA."))),
                        React.createElement("button", { onClick: () => navigate('tenants'), className: "flex min-h-11 items-center gap-2 font-semibold text-amber-800" },
                            "Duy\u1EC7t h\u1ED3 s\u01A1 ngay ",
                            React.createElement(Icon, { name: "arrow", size: 17 }))),
                    React.createElement("section", null,
                        React.createElement("div", { className: "mb-5 flex flex-wrap items-center justify-between gap-3" },
                            React.createElement("div", { className: "flex items-center gap-3" },
                                React.createElement("h2", { className: "text-lg font-bold" }, "S\u01A1 \u0111\u1ED3 ph\u00F2ng"),
                                React.createElement("span", { className: "rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs text-slate-500" },
                                    rooms.length,
                                    " ph\u00F2ng")),
                            React.createElement("div", { className: "flex items-center gap-4 text-xs text-slate-500" }, [['bg-emerald-500', 'Đang thuê'], ['bg-slate-400', 'Trống'], ['bg-amber-500', 'Đặt cọc / chờ bàn giao']].map(([c, l]) => React.createElement("span", { key: l, className: "flex items-center gap-1.5" },
                                React.createElement("span", { className: `h-2 w-2 rounded-full ${c}` }),
                                l)))),
                        React.createElement("div", { className: "mb-5 flex flex-wrap justify-between gap-3" },
                            React.createElement("div", { className: "flex flex-wrap gap-1 rounded-lg border border-slate-200 bg-white p-1" }, [['all', 'Tất cả', rooms.length], ['rented', 'Đang thuê', rooms.filter(r => r.status === 'rented').length], ['empty', 'Phòng trống', rooms.length - rented.length], ['pending', 'Chờ duyệt', rooms.filter(r => r.status === 'pending').length]].map(([key, label, count]) => React.createElement("button", { key: key, onClick: () => setFilter(String(key)), className: `flex min-h-10 items-center gap-2 rounded-md px-3 font-medium ${filter === key ? 'bg-teal-50 text-teal-700' : 'text-slate-500 hover:bg-slate-50'}` },
                                label,
                                React.createElement("span", { className: `rounded px-1.5 text-xs ${filter === key ? 'bg-teal-100' : 'bg-slate-100'}` }, count)))),
                            React.createElement("div", { className: "flex gap-3" },
                                React.createElement("div", { className: "relative" },
                                    React.createElement(Icon, { name: "search", size: 17, className: "absolute left-3 top-3.5 text-slate-400" }),
                                    React.createElement("input", { "aria-label": "T\u00ECm ph\u00F2ng", className: `${input} w-44 pl-9`, placeholder: "T\u00ECm s\u1ED1 ph\u00F2ng...", value: search, onChange: e => setSearch(e.target.value) })),
                                React.createElement("select", { "aria-label": "Ch\u1ECDn t\u1EA7ng", className: input, value: floor, onChange: e => setFloor(e.target.value) },
                                    React.createElement("option", { value: "all" }, "T\u1EA5t c\u1EA3 t\u1EA7ng"),
                                    [1, 2, 3].map(n => React.createElement("option", { key: n, value: n },
                                        "T\u1EA7ng ",
                                        n))))),
                        [1, 2, 3].filter(f => shown.some(r => r.floor === f)).map(f => React.createElement("div", { key: f, className: "mb-6" },
                            React.createElement("div", { className: "mb-3 flex items-center gap-2 text-slate-500" },
                                React.createElement(Icon, { name: "home", size: 16 }),
                                React.createElement("h3", { className: "text-sm font-semibold" },
                                    "T\u1EA7ng ",
                                    f),
                                React.createElement("span", { className: "text-xs" },
                                    "\u00B7 ",
                                    shown.filter(r => r.floor === f).length,
                                    " ph\u00F2ng"),
                                React.createElement("span", { className: "ml-2 h-px flex-1 bg-slate-200" })),
                            React.createElement("div", { className: "grid gap-4 md:grid-cols-2 xl:grid-cols-4" }, shown.filter(r => r.floor === f).map(r => React.createElement("article", { key: r.id, className: `overflow-hidden rounded-xl border bg-white transition-shadow hover:shadow-md ${r.status === 'empty' ? 'border-dashed border-slate-300' : 'border-slate-200'}` },
                                React.createElement("div", { className: "p-4" },
                                    React.createElement("div", { className: "mb-4 flex items-start justify-between gap-1" },
                                        React.createElement("div", null,
                                            React.createElement("h3", { className: "text-lg font-bold" },
                                                "Ph\u00F2ng ",
                                                r.id),
                                            React.createElement("p", { className: "mt-0.5 text-xs text-slate-500" },
                                                r.area,
                                                " m\u00B2 ",
                                                React.createElement("span", { className: "mx-1" }, "\u00B7"),
                                                " T\u1EA7ng ",
                                                r.floor)),
                                        React.createElement(Badge, { tone: r.status === 'empty' ? 'gray' : r.status === 'pending' ? 'amber' : 'green' }, r.status === 'empty' ? 'Trống' : r.status === 'pending' ? 'Đặt cọc / chờ bàn giao' : 'Đang thuê')),
                                    React.createElement("div", { className: "flex h-9 items-center gap-2 text-slate-600" }, r.status === 'empty' ? React.createElement(React.Fragment, null,
                                        React.createElement("span", { className: "flex h-7 w-7 items-center justify-center rounded-full bg-slate-50 text-slate-400" },
                                            React.createElement(Icon, { name: "users", size: 15 })),
                                        React.createElement("span", { className: "text-slate-500" }, "Ch\u01B0a c\u00F3 kh\u00E1ch thu\u00EA")) : React.createElement(React.Fragment, null,
                                        React.createElement("span", { className: `flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold ${Number(r.id) % 2 === 0 ? 'bg-indigo-50 text-indigo-600' : 'bg-orange-50 text-orange-800'}` }, r.name.split(' ').slice(-2).map(x => x[0]).join('')),
                                        React.createElement("span", { className: "truncate font-medium" }, r.name))),
                                    React.createElement("div", { className: "mt-3 flex items-baseline justify-between" },
                                        React.createElement("span", { className: "text-xs text-slate-500" }, "Gi\u00E1 thu\u00EA / th\u00E1ng"),
                                        React.createElement("span", { className: "font-bold text-slate-800" }, money(r.rent)))),
                                React.createElement("button", { onClick: () => { setSelected(r); setModal('room'); }, className: `flex min-h-11 w-full items-center justify-center gap-2 border-t text-xs font-semibold ${r.status === 'empty' ? 'border-teal-100 bg-teal-50 text-teal-700 hover:bg-teal-100' : 'border-slate-100 text-slate-600 hover:bg-slate-50'}` },
                                    React.createElement(Icon, { name: r.status === 'empty' ? 'plus' : 'file', size: 14 }),
                                    r.status === 'empty' ? 'Tạo hợp đồng' : 'Xem chi tiết',
                                    r.status !== 'empty' && React.createElement(Icon, { name: "chevron", size: 12 }))))))),
                        !shown.length && React.createElement("p", { className: "rounded-xl border border-slate-200 bg-white p-12 text-center text-slate-500" }, "Kh\u00F4ng t\u00ECm th\u1EA5y ph\u00F2ng ph\u00F9 h\u1EE3p."))),
                page === 'leads' && React.createElement("section", { className: "overflow-hidden rounded-xl border border-slate-200 bg-white" },
                    React.createElement("div", { className: "flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-5" },
                        React.createElement("div", null,
                            React.createElement("h2", { className: "text-lg font-semibold" }, "Danh s\u00E1ch kh\u00E1ch quan t\u00E2m"),
                            React.createElement("p", { className: "mt-1 text-slate-500" }, "Ghi nh\u1EADn nhu c\u1EA7u, l\u1ECBch xem ph\u00F2ng v\u00E0 ti\u1EBFn \u0111\u1ED9 t\u01B0 v\u1EA5n.")),
                        React.createElement("span", { className: "rounded-md bg-slate-100 px-3 py-2 text-xs text-slate-600" },
                            (overview.leads || []).filter((x) => x.source !== 'Báo cáo sự cố' && !['Đã chốt', 'Không thuê'].includes(x.status)).length,
                            " kh\u00E1ch \u0111ang theo d\u00F5i")),
                    React.createElement("div", { className: "overflow-x-auto" },
                        React.createElement("table", { className: "w-full min-w-[900px] text-left" },
                            React.createElement("thead", { className: "bg-slate-50 text-xs text-slate-500" },
                                React.createElement("tr", null, ['Khách / liên hệ', 'Phòng quan tâm', 'Lịch liên hệ / xem', 'Trạng thái', 'Ghi chú', 'Thao tác'].map(x => React.createElement("th", { key: x, className: "px-4 py-3 font-medium" }, x)))),
                            React.createElement("tbody", null, (overview.leads || []).filter((x) => x.source !== 'Báo cáo sự cố' && `${x.name} ${x.phone} ${x.email || ''} ${x.room_id || ''}`.toLowerCase().includes(search.toLowerCase())).map((lead) => React.createElement("tr", { key: lead.id, className: "border-t border-slate-100" },
                                React.createElement("td", { className: "px-4 py-4" },
                                    React.createElement("strong", null, lead.name),
                                    React.createElement("span", { className: "mt-1 block text-xs text-slate-500" },
                                        lead.phone,
                                        lead.email ? ` · ${lead.email}` : '')),
                                React.createElement("td", { className: "px-4 py-4" },
                                    React.createElement("select", { "aria-label": `Phòng quan tâm của ${lead.name}`, className: `${input} min-h-9`, value: lead.room_id || '', onChange: async (e) => { try {
                                            await api('/api/admin/leads', { action: 'assign_room', id: lead.id, room_id: e.target.value });
                                            await refresh();
                                            notify('Đã cập nhật phòng khách quan tâm');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } },
                                        React.createElement("option", { value: "" }, "Ch\u01B0a ch\u1ECDn ph\u00F2ng"),
                                        rooms.filter((r) => r.status === 'empty' || String(r.id) === String(lead.room_id)).map((r) => React.createElement("option", { key: r.id, value: r.id },
                                            "Ph\u00F2ng ",
                                            r.id,
                                            " \u00B7 ",
                                            money(r.rent)))),
                                    React.createElement("span", { className: "block text-xs text-slate-500" }, lead.source || 'Khách hỏi thuê')),
                                React.createElement("td", { className: "px-4 py-4" }, lead.contact_date || 'Chưa hẹn'),
                                React.createElement("td", { className: "px-4 py-4" },
                                    React.createElement("select", { "aria-label": `Trạng thái khách ${lead.name}`, className: `${input} min-h-9`, value: lead.status || 'Mới tiếp nhận', onChange: async (e) => { try {
                                            await api('/api/admin/leads', { action: 'status', id: lead.id, status: e.target.value });
                                            await refresh();
                                            notify('Đã cập nhật tiến độ khách');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } },
                                        React.createElement("option", null, "M\u1EDBi ti\u1EBFp nh\u1EADn"),
                                        React.createElement("option", null, "\u0110\u00E3 li\u00EAn h\u1EC7"),
                                        React.createElement("option", null, "\u0110\u00E3 h\u1EB9n xem"),
                                        React.createElement("option", null, "\u0110\u00E3 xem ph\u00F2ng"),
                                        React.createElement("option", null, "Ch\u1EDD \u0111\u1EB7t c\u1ECDc"),
                                        ['Đã đặt cọc', 'Đã chốt'].includes(lead.status) && React.createElement("option", { value: lead.status, disabled: true }, lead.status),
                                        React.createElement("option", null, "Kh\u00F4ng thu\u00EA"))),
                                React.createElement("td", { className: "max-w-56 px-4 py-4 text-sm text-slate-600" },
                                    lead.note || '—',
                                    React.createElement("button", { className: "mt-2 block text-xs font-semibold text-teal-700 underline", onClick: async () => { const contact_date = prompt('Lịch liên hệ hoặc xem phòng (YYYY-MM-DDTHH:mm), để trống nếu chưa hẹn:', lead.contact_date || ''); if (contact_date === null)
                                            return; const note = prompt('Cập nhật nhu cầu / ghi chú:', lead.note || ''); if (note === null)
                                            return; try {
                                            await api('/api/admin/leads', { action: 'update', id: lead.id, contact_date, note });
                                            await refresh();
                                            notify('Đã cập nhật lịch hẹn và ghi chú');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } }, "S\u1EEDa l\u1ECBch / ghi ch\u00FA")),
                                React.createElement("td", { className: "px-4 py-4" }, !['Đã chốt', 'Không thuê'].includes(lead.status) && React.createElement("button", { className: "min-h-10 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: () => { const room = rooms.find((r) => String(r.id) === String(lead.room_id) && r.status === 'empty'); if (!room) {
                                        notify('Gán phòng trống cho khách trước khi nhận cọc.');
                                        return;
                                    } setWorkflowLead(lead); setSelected(room); setModal('deposit'); } }, "Nh\u1EADn c\u1ECDc")))))),
                        !(overview.leads || []).some((x) => x.source !== 'Báo cáo sự cố' && `${x.name} ${x.phone} ${x.email || ''} ${x.room_id || ''}`.toLowerCase().includes(search.toLowerCase())) && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 kh\u00E1ch h\u1ECFi thu\u00EA."))),
                page === 'tenants' && React.createElement("section", { className: "rounded-xl border border-slate-200 bg-white" },
                    React.createElement("div", { className: "border-b border-slate-200 p-5" },
                        React.createElement("h2", { className: "text-lg font-semibold" }, "Kh\u00E1ch thu\u00EA \u0111ang \u1EDF"),
                        React.createElement("p", { className: "mt-1 text-slate-500" }, "Th\u00F4ng tin ng\u01B0\u1EDDi thu\u00EA v\u00E0 h\u1ED3 s\u01A1 kh\u00E1ch thu\u00EA.")),
                    rented.filter(r => `${r.id} ${r.name} ${r.phone || ''}`.toLowerCase().includes(search.toLowerCase())).map(r => React.createElement("div", { key: r.id, className: "flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 p-5" },
                        React.createElement("div", { className: "flex items-center gap-4" },
                            React.createElement("span", { className: "flex h-11 w-11 items-center justify-center rounded-full bg-teal-50 font-semibold text-teal-700" }, r.name.split(' ').at(-1)?.[0] || '?'),
                            React.createElement("div", null,
                                React.createElement("p", { className: "font-semibold" }, r.name || 'Chưa có tên người thuê'),
                                React.createElement("p", { className: "mt-1 text-slate-500" },
                                    "Ph\u00F2ng ",
                                    r.id,
                                    " \u00B7 ",
                                    r.phone || 'Chưa có số điện thoại'))),
                        React.createElement("div", { className: "flex items-center gap-4" },
                            React.createElement(Badge, { tone: r.hasId ? 'green' : 'amber' }, r.hasId ? 'Đã lưu hồ sơ' : 'Chưa có ảnh'),
                            React.createElement("button", { className: secondary, onClick: () => review(r) },
                                "Xem h\u1ED3 s\u01A1 ",
                                React.createElement(Icon, { name: "arrow", size: 16 }))))),
                    (overview.contracts || []).filter((c) => c.status === 'Chờ xác minh' && `${c.room_id} ${c.tenant} ${c.phone}`.toLowerCase().includes(search.toLowerCase())).length > 0 && React.createElement("div", { className: "border-t border-slate-200" },
                        React.createElement("div", { className: "border-b border-slate-100 p-5" },
                            React.createElement("h2", { className: "text-lg font-semibold" }, "H\u1ED3 s\u01A1 ch\u1EDD x\u00E1c minh"),
                            React.createElement("p", { className: "mt-1 text-slate-500" }, "M\u1EDF h\u1ED3 s\u01A1 \u0111\u1EC3 xem \u1EA3nh v\u00E0 x\u00E1c minh tr\u01B0\u1EDBc khi duy\u1EC7t.")),
                        overview.contracts.filter((c) => c.status === 'Chờ xác minh' && `${c.room_id} ${c.tenant} ${c.phone}`.toLowerCase().includes(search.toLowerCase())).map((c) => React.createElement("div", { key: c.id, className: "flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 p-5" },
                            React.createElement("div", { className: "flex items-center gap-4" },
                                React.createElement("span", { className: "flex h-11 w-11 items-center justify-center rounded-full bg-amber-50 font-semibold text-amber-800" }, c.tenant.split(' ').at(-1)?.[0] || '?'),
                                React.createElement("div", null,
                                    React.createElement("p", { className: "font-semibold" }, c.tenant),
                                    React.createElement("p", { className: "mt-1 text-slate-500" },
                                        "Ph\u00F2ng ",
                                        c.room_id,
                                        " \u00B7 ",
                                        c.phone,
                                        " \u00B7 sinh ",
                                        c.birth_date))),
                            React.createElement("div", { className: "flex items-center gap-4" },
                                React.createElement(Badge, { tone: "amber" }, c.id_image_mime === 'image/svg+xml' ? 'Ảnh minh họa · Chờ xác minh' : c.has_id ? 'Đã có ảnh · Chờ xác minh' : 'Chưa có ảnh CCCD'),
                                React.createElement("button", { className: secondary, onClick: () => { const room = rooms.find(r => r.id === String(c.room_id)); setSelected({ floor: 0, status: 'empty', rent: 0, area: 0, building: '', ...room, id: String(c.room_id), name: c.tenant, phone: c.phone, birth_date: c.birth_date, contractId: c.id, contractStatus: c.status, hasId: !!c.has_id, isDemoImage: c.id_image_mime === 'image/svg+xml' }); setModal('kyc'); } },
                                    "Xem h\u1ED3 s\u01A1 ",
                                    React.createElement(Icon, { name: "arrow", size: 16 })))))),
                    !rented.length && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 kh\u00E1ch thu\u00EA.")),
                page === 'contracts' && React.createElement("section", { className: "overflow-hidden rounded-xl border border-slate-200 bg-white" },
                    React.createElement("div", { className: "flex flex-wrap justify-between gap-3 p-5" },
                        React.createElement("div", { className: "relative" },
                            React.createElement(Icon, { name: "search", size: 18, className: "absolute left-3 top-3 text-slate-400" }),
                            React.createElement("input", { className: `${input} pl-10`, placeholder: "T\u00ECm h\u1EE3p \u0111\u1ED3ng, kh\u00E1ch thu\u00EA...", "aria-label": "T\u00ECm h\u1EE3p \u0111\u1ED3ng", value: search, onChange: e => setSearch(e.target.value) })),
                        React.createElement("select", { className: input, value: contractFilter, onChange: e => setContractFilter(e.target.value), "aria-label": "Tr\u1EA1ng th\u00E1i h\u1EE3p \u0111\u1ED3ng" },
                            React.createElement("option", { value: "all" }, "T\u1EA5t c\u1EA3 tr\u1EA1ng th\u00E1i"),
                            React.createElement("option", { value: "active" }, "\u0110ang thu\u00EA"),
                            React.createElement("option", { value: "pending" }, "Ch\u1EDD k\u00FD h\u1EE3p \u0111\u1ED3ng"),
                            React.createElement("option", { value: "handover" }, "Ch\u1EDD b\u00E0n giao"),
                            React.createElement("option", { value: "closing" }, "K\u1EBFt th\u00FAc h\u1EE3p \u0111\u1ED3ng"),
                            React.createElement("option", { value: "ended" }, "\u0110\u00E3 k\u1EBFt th\u00FAc"))),
                    contractFilter === 'closing' && React.createElement("p", { className: "border-t border-slate-100 bg-amber-50 px-5 py-3 text-sm text-amber-900" }, "Theo d\u00F5i h\u1EE3p \u0111\u1ED3ng c\u00F3 y\u00EAu c\u1EA7u tr\u1EA3 ph\u00F2ng: ch\u1ED1t ch\u1EC9 s\u1ED1, ki\u1EC3m tra t\u00E0i s\u1EA3n, nh\u1EADn ch\u00ECa kh\u00F3a v\u00E0 thanh l\u00FD t\u1EA1i \u0111\u00E2y."),
                    React.createElement("div", { className: "overflow-x-auto" },
                        React.createElement("table", { className: "w-full min-w-[950px] text-left" },
                            React.createElement("thead", { className: "border-y border-slate-200 bg-slate-50 text-xs text-slate-500" },
                                React.createElement("tr", null, ['Mã hợp đồng', 'Phòng / Khách thuê', 'CCCD', 'Bắt đầu / Kết thúc', 'Trạng thái', 'Thao tác'].map(s => React.createElement("th", { className: "px-5 py-4 font-medium", key: s }, s)))),
                            React.createElement("tbody", null, (overview.contracts || []).filter((c) => `${c.id} ${c.tenant} ${c.room_id}`.toLowerCase().includes(search.toLowerCase())).filter((c) => contractFilter === 'all' || (contractFilter === 'active' ? c.status === 'Đang thuê' : contractFilter === 'pending' ? (['Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status) || (c.status === 'Chờ bàn giao' && Number(c.electronic_signed) !== 1)) : contractFilter === 'handover' ? c.status === 'Chờ bàn giao' && Number(c.electronic_signed) === 1 : contractFilter === 'closing' ? workflowData.moveouts.some((m) => String(m.contract_id) === String(c.id) && m.status === 'Chờ đến ngày') : ['Đã thanh lý', 'Đã kết thúc', 'Đã hủy'].includes(c.status))).map((c) => { const moveout = workflowData.moveouts.find((m) => String(m.contract_id) === String(c.id) && m.status === 'Chờ đến ngày'); const returned = hasReturnRecord(c.id); const electronicSigned = Number(c.electronic_signed) === 1; return React.createElement("tr", { key: c.id, className: "border-b border-slate-100" },
                                React.createElement("td", { className: "px-5 py-5 font-semibold text-teal-700" }, c.id),
                                React.createElement("td", { className: "px-5 py-5" },
                                    React.createElement("p", { className: "font-semibold" },
                                        "Ph\u00F2ng ",
                                        c.room_id),
                                    React.createElement("p", { className: "mt-1 text-slate-500" }, c.tenant)),
                                React.createElement("td", { className: "px-5 py-5" },
                                    React.createElement(Badge, { tone: c.has_id ? 'green' : 'amber' }, c.has_id ? 'Đã lưu' : 'Chưa có')),
                                React.createElement("td", { className: "px-5 py-5 text-slate-600" },
                                    React.createElement("p", null, c.start_date),
                                    React.createElement("p", { className: "mt-1" }, c.end_date || 'Không ghi ngày kết thúc')),
                                React.createElement("td", { className: "px-5 py-5" },
                                    React.createElement(Badge, { tone: c.status === 'Chờ bàn giao' && !electronicSigned ? 'amber' : c.status === 'Đang thuê' || c.status === 'Đã ký' ? 'green' : ['Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status) ? 'amber' : 'gray' }, c.status === 'Chờ bàn giao' && !electronicSigned ? (c.electronic_status || 'Chưa có hợp đồng điện tử') : c.status)),
                                React.createElement("td", { className: "px-5 py-4" },
                                    React.createElement("div", { className: "flex flex-wrap items-center gap-2" },
                                        React.createElement("button", { className: "min-h-10 px-2 text-teal-700", onClick: () => openContract(c) }, ['Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status) ? 'Mở hợp đồng điện tử' : 'Hợp đồng điện tử'),
                                        c.status === 'Chờ bàn giao' && electronicSigned && React.createElement(React.Fragment, null,
                                            React.createElement("button", { className: "min-h-10 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: () => { setWorkflowContract(c); setModal('workflow-handover'); } }, "B\u00E0n giao ph\u00F2ng"),
                                            React.createElement("button", { className: "min-h-10 rounded-lg border border-slate-200 px-3 text-xs text-teal-700", onClick: async () => { const service_name = prompt('Tên dịch vụ (ví dụ Wi-Fi, gửi xe):'); if (!service_name)
                                                    return; const unit_rate = prompt('Đơn giá áp dụng mỗi tháng:', '0'); if (unit_rate === null)
                                                    return; try {
                                                    await api('/api/admin/workflow/service', { contract: c.id, service_name, unit: 'tháng', calculation: 'Cố định theo tháng', unit_rate: Number(unit_rate) });
                                                    await refresh();
                                                    notify('Đã thêm dịch vụ vào hợp đồng');
                                                }
                                                catch (err) {
                                                    notify(err.message);
                                                } } }, "Th\u00EAm d\u1ECBch v\u1EE5")),
                                        c.status === 'Chờ bàn giao' && !electronicSigned && React.createElement(Badge, { tone: "amber" }, "Ch\u1EDD k\u00FD \u0111\u1EE7 hai b\u00EAn"),
                                        c.status === 'Đang thuê' && !moveout && React.createElement(React.Fragment, null,
                                            React.createElement("button", { className: "min-h-10 rounded-lg border border-slate-200 px-3 text-xs text-teal-700", onClick: async () => { try {
                                                    const r = await api('/api/admin/workflow/initial-invoice', { contract: c.id, month: monthLocal });
                                                    await refresh();
                                                    notify(`Đã lập hóa đơn ${r.invoice}, tổng ${money(r.total)}. Ghi nhận khoản đã thu tại Hóa đơn.`);
                                                }
                                                catch (err) {
                                                    notify(err.message);
                                                } } }, "H\u00F3a \u0111\u01A1n k\u1EF3 \u0111\u1EA7u"),
                                            React.createElement("button", { className: "min-h-10 rounded-lg border border-slate-200 px-3 text-xs text-amber-800", onClick: () => { setWorkflowContract(c); setModal('workflow-moveout'); } }, "B\u00E1o tr\u1EA3 ph\u00F2ng"),
                                            React.createElement("button", { className: "min-h-10 px-2 text-teal-700", onClick: () => { setWorkflowContract(c); setModal('transfer'); } }, "Chuy\u1EC3n ph\u00F2ng"),
                                            React.createElement("button", { className: "min-h-10 px-2 text-teal-700", onClick: () => { setWorkflowContract(c); setRenewalSignature(''); setRenewalConsent(false); setModal('renew'); } }, "Gia h\u1EA1n")),
                                        c.status === 'Đang thuê' && moveout && moveout.planned_date <= workflowToday && !returned && React.createElement("button", { className: "min-h-10 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: () => { setWorkflowContract(moveout); setWorkflowCloseDraft(null); setModal('workflow-meter'); } }, "\u0110\u1ED1i so\u00E1t cu\u1ED1i k\u1EF3"),
                                        c.status === 'Đang thuê' && moveout && moveout.planned_date > workflowToday && React.createElement(Badge, { tone: "amber" },
                                            "Tr\u1EA3 ph\u00F2ng ",
                                            moveout.planned_date),
                                        c.status === 'Đang thuê' && moveout && returned && React.createElement("button", { className: "min-h-10 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: async () => { if (!window.confirm('Xác nhận khách đã trả chìa khóa và hoàn tất thu/hoàn tiền?'))
                                                return; try {
                                                const r = await api('/api/admin/workflow/liquidate', { contract: c.id, keys_returned: true });
                                                await refresh();
                                                notify(`Đã thanh lý; hoàn cọc ${money(r.refund)}`);
                                            }
                                            catch (err) {
                                                notify(err.message);
                                            } } }, "Nh\u1EADn ch\u00ECa kh\u00F3a & thanh l\u00FD"),
                                        workflowData.renewals.filter((x) => String(x.contract_id) === String(c.id) && x.status === 'Chờ chủ trọ xác nhận').map((x) => React.createElement("button", { key: x.id, className: "min-h-10 rounded-lg bg-amber-600 px-3 text-xs font-semibold text-white", onClick: () => { setWorkflowContract(c); setModal('renew'); } }, "Ki\u1EC3m tra & x\u00E1c nh\u1EADn gia h\u1EA1n"))))); }))),
                        !overview.contracts?.length && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 h\u1EE3p \u0111\u1ED3ng."))),
                page === 'utilities' && React.createElement("section", { className: "overflow-hidden rounded-xl border border-slate-200 bg-white" },
                    React.createElement("div", { className: "flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-5" },
                        React.createElement("div", null,
                            React.createElement("h2", { className: "text-lg font-semibold" }, "Ch\u1EC9 s\u1ED1 \u0111i\u1EC7n n\u01B0\u1EDBc theo ph\u00F2ng"),
                            React.createElement("p", { className: "mt-1 text-slate-500" }, "M\u1ED7i ph\u00F2ng hi\u1EC3n th\u1ECB m\u1ED9t d\u00F2ng; ch\u1EC9 s\u1ED1 ch\u1EDD duy\u1EC7t ch\u01B0a \u0111\u01B0\u1EE3c t\u00EDnh v\u00E0o h\u00F3a \u0111\u01A1n.")),
                        React.createElement("button", { className: secondary, onClick: async () => { const contract = prompt('Mã hợp đồng đang thuê:'); if (!contract)
                                return; const month = prompt('Kỳ ghi (YYYY-MM):', monthLocal); if (!month)
                                return; const utility = prompt('Loại công-tơ: nhập Điện hoặc Nước'); if (!utility)
                                return; const reading = prompt('Chỉ số tuyệt đối trên mặt công-tơ:'); if (reading === null)
                                return; try {
                                await api('/api/admin/reading-entry', { contract, month, utility, reading: Number(reading) });
                                await refresh();
                                notify('Đã lưu và duyệt chỉ số');
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "Nh\u1EADp ch\u1EC9 s\u1ED1 qu\u1EA3n l\u00FD")),
                    React.createElement("div", { className: "overflow-x-auto" },
                        React.createElement("table", { className: "w-full min-w-[900px] text-left" },
                            React.createElement("thead", { className: "bg-slate-50 text-xs text-slate-500" },
                                React.createElement("tr", null, ['Phòng / Khách thuê', 'Chỉ số điện', 'Chỉ số nước'].map(h => React.createElement("th", { className: "px-4 py-3", key: h }, h)))),
                            React.createElement("tbody", null, (() => { const grouped = new Map(); rented.filter(r => `${r.id} ${r.name}`.toLowerCase().includes(search.toLowerCase())).forEach(r => grouped.set(String(r.id), { room_id: String(r.id), tenant: r.name, electric: [], water: [] })); (overview.readings || []).filter((r) => `${r.room_id} ${r.tenant}`.toLowerCase().includes(search.toLowerCase())).forEach((r) => { const key = String(r.room_id); if (!grouped.has(key))
                                grouped.set(key, { room_id: key, tenant: r.tenant, electric: [], water: [] }); grouped.get(key)[r.utility === 'Điện' ? 'electric' : 'water'].push(r); }); return [...grouped.values()].sort((a, b) => a.room_id.localeCompare(b.room_id, undefined, { numeric: true })).map(room => React.createElement("tr", { key: room.room_id, className: "border-t border-slate-100" },
                                React.createElement("td", { className: "px-4 py-4 align-top font-semibold" },
                                    "Ph\u00F2ng ",
                                    room.room_id,
                                    React.createElement("span", { className: "block text-xs font-normal text-slate-500" }, room.tenant)),
                                ['electric', 'water'].map(kind => React.createElement("td", { key: kind, className: "px-4 py-3 align-top" },
                                    React.createElement("div", { className: "space-y-2" },
                                        room[kind].length === 0 && React.createElement("p", { className: "p-2 text-xs text-slate-400" }, "Ch\u01B0a c\u00F3 ch\u1EC9 s\u1ED1"),
                                        room[kind].map((r) => React.createElement("div", { key: r.id, className: "min-w-[340px] rounded-lg border border-slate-100 bg-slate-50 p-3" },
                                            React.createElement("div", { className: "flex flex-wrap items-center justify-between gap-2" },
                                                React.createElement("strong", { className: "text-sm" }, r.month),
                                                React.createElement(Badge, { tone: r.status === 'Đã duyệt' ? 'green' : r.status === 'Từ chối' ? 'red' : 'amber' }, r.status)),
                                            React.createElement("p", { className: "mt-1 text-xs text-slate-600" },
                                                Number(r.previous_reading || 0).toLocaleString('vi-VN'),
                                                " \u2192 ",
                                                React.createElement("strong", null, Number(r.reading || 0).toLocaleString('vi-VN')),
                                                " \u00B7 d\u00F9ng ",
                                                Number(r.usage || 0).toLocaleString('vi-VN')),
                                            r.alert && React.createElement("p", { className: "mt-1 text-xs font-semibold text-red-700" },
                                                "C\u1EA3nh b\u00E1o: ",
                                                r.alert,
                                                "."),
                                            r.status === 'Chờ duyệt' && React.createElement("div", { className: "mt-2 flex flex-wrap gap-2" },
                                                React.createElement("button", { className: "min-h-9 rounded-lg border border-slate-200 bg-white px-3 text-xs font-semibold text-teal-700", onClick: async () => { const w = window.open('about:blank', '_blank'); try {
                                                        const response = await fetch(`/api/admin/meter-image?id=${r.id}`, { headers: { Authorization: `Bearer ${token}` } });
                                                        if (!response.ok)
                                                            throw new Error('Không tải được ảnh công tơ');
                                                        const url = URL.createObjectURL(await response.blob());
                                                        if (w) {
                                                            w.document.write(`<img src="${url}" style="max-width:100%;height:auto"/>`);
                                                            w.onunload = () => URL.revokeObjectURL(url);
                                                        }
                                                        else
                                                            URL.revokeObjectURL(url);
                                                    }
                                                    catch (err) {
                                                        w?.close();
                                                        notify(err.message);
                                                    } } }, "Xem \u1EA3nh"),
                                                React.createElement("button", { className: "min-h-9 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: () => reviewReading(r.id, 'approve') }, "Duy\u1EC7t"),
                                                React.createElement("button", { className: "min-h-9 rounded-lg border border-red-200 bg-white px-3 text-xs font-semibold text-red-700", onClick: () => reviewReading(r.id, 'reject') }, "T\u1EEB ch\u1ED1i"))))))))); })())),
                        !overview.readings?.length && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 ch\u1EC9 s\u1ED1 \u0111i\u1EC7n n\u01B0\u1EDBc."))),
                page === 'invoices' && React.createElement(React.Fragment, null,
                    React.createElement("div", { className: "mb-5 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-teal-100 bg-teal-50 p-4" },
                        React.createElement("span", { className: "text-teal-800" }, "Theo d\u00F5i h\u00F3a \u0111\u01A1n v\u00E0 tr\u1EA1ng th\u00E1i thanh to\u00E1n."),
                        React.createElement("span", { className: "font-semibold text-teal-800" }, monthLabel)),
                    React.createElement("div", { className: "overflow-x-auto rounded-xl border border-slate-200 bg-white" },
                        React.createElement("table", { className: "w-full min-w-[760px] text-left" },
                            React.createElement("thead", { className: "bg-slate-50 text-xs text-slate-500" },
                                React.createElement("tr", null, ['Mã hóa đơn', 'Phòng / Người thuê', 'Tháng', 'Tổng tiền', 'Thanh toán', 'Chi tiết'].map(h => React.createElement("th", { className: "px-5 py-4", key: h }, h)))),
                            React.createElement("tbody", null, (overview.invoices || []).map((i) => React.createElement("tr", { key: i.id, className: "border-t border-slate-100" },
                                React.createElement("td", { className: "px-5 py-4 font-semibold" }, i.id),
                                React.createElement("td", { className: "px-5 py-4" },
                                    "Ph\u00F2ng ",
                                    i.room_id,
                                    React.createElement("span", { className: "block text-xs text-slate-500" }, i.tenant)),
                                React.createElement("td", { className: "px-5 py-4" }, i.month),
                                React.createElement("td", { className: "px-5 py-4 font-semibold" }, money(i.total)),
                                React.createElement("td", { className: "px-5 py-4" },
                                    React.createElement(Badge, { tone: i.status === 'Đã thanh toán' ? 'green' : 'amber' }, i.status),
                                    i.status !== 'Đã thanh toán' && React.createElement("button", { className: "mt-2 block min-h-9 rounded-lg border border-slate-200 px-3 text-xs text-teal-700", onClick: async () => { try {
                                            await api('/api/admin/remind', { invoice: i.id });
                                            notify('Đã gửi nhắc thanh toán trong app khách thuê');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } }, "Nh\u1EAFc thanh to\u00E1n"),
                                    i.status === 'Chờ xác nhận thanh toán' && React.createElement(React.Fragment, null,
                                        React.createElement("button", { className: "mt-2 block min-h-9 rounded-lg bg-teal-600 px-3 text-xs font-semibold text-white", onClick: async () => { try {
                                                await api('/api/admin/payment-review', { invoice: i.id, action: 'approve' });
                                                await refresh();
                                                notify('Đã xác nhận thanh toán');
                                            }
                                            catch (err) {
                                                notify(err.message);
                                            } } }, "X\u00E1c nh\u1EADn \u0111\u00E3 nh\u1EADn ti\u1EC1n"),
                                        React.createElement("button", { className: "mt-2 block min-h-9 rounded-lg border border-red-200 px-3 text-xs font-semibold text-red-700", onClick: async () => { try {
                                                await api('/api/admin/payment-review', { invoice: i.id, action: 'reject' });
                                                await refresh();
                                                notify('Đã từ chối xác nhận thanh toán');
                                            }
                                            catch (err) {
                                                notify(err.message);
                                            } } }, "T\u1EEB ch\u1ED1i x\u00E1c nh\u1EADn")),
                                    i.status === 'Chờ thanh toán' && React.createElement("button", { className: "mt-2 block min-h-9 rounded-lg border border-slate-200 px-3 text-xs font-semibold text-red-700", onClick: async () => { try {
                                            await api('/api/admin/payment-review', { invoice: i.id, action: 'cancel_qr' });
                                            await refresh();
                                            notify('Đã hủy mã QR thanh toán');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } }, "H\u1EE7y m\u00E3 QR")),
                                React.createElement("td", { className: "px-5 py-4" },
                                    React.createElement("button", { className: "min-h-10 rounded-lg border border-slate-200 px-3 font-medium text-teal-700 hover:bg-teal-50", onClick: async () => { try {
                                            setInvoiceDetails(await api(`/api/admin/invoice-details?id=${encodeURIComponent(i.id)}`));
                                            setModal('invoice');
                                        }
                                        catch (err) {
                                            notify(err.message);
                                        } } }, "Chi ti\u1EBFt")))))),
                        !overview.invoices?.length && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 h\u00F3a \u0111\u01A1n."))),
                page === 'maintenance' && React.createElement("section", { className: "overflow-hidden rounded-xl border border-slate-200 bg-white" },
                    React.createElement("div", { className: "border-b border-slate-200 p-5" },
                        React.createElement("h2", { className: "text-lg font-semibold" }, "B\u00E1o c\u00E1o s\u1EF1 c\u1ED1 t\u1EEB kh\u00E1ch thu\u00EA"),
                        React.createElement("p", { className: "mt-1 text-slate-500" }, "C\u00E1c y\u00EAu c\u1EA7u b\u1EA3o tr\u00EC \u0111\u01B0\u1EE3c g\u1EEDi t\u1EEB \u1EE9ng d\u1EE5ng kh\u00E1ch.")),
                    (overview.leads || []).filter((x) => x.source === 'Báo cáo sự cố').map((x) => React.createElement("article", { key: x.id, className: "border-b border-slate-100 p-5" },
                        React.createElement("div", { className: "flex flex-wrap items-center justify-between gap-3" },
                            React.createElement("div", null,
                                React.createElement("p", { className: "font-semibold" },
                                    "Ph\u00F2ng ",
                                    x.room_id,
                                    " \u00B7 ",
                                    x.name),
                                React.createElement("p", { className: "mt-1 text-sm text-slate-500" },
                                    x.phone,
                                    " \u00B7 ",
                                    x.contact_date)),
                            React.createElement("select", { "aria-label": `Trạng thái sự cố phòng ${x.room_id}`, className: `${input} min-h-10`, value: x.status || 'Mới', onChange: async (e) => { try {
                                    await api('/api/admin/leads', { action: 'incident_status', id: x.id, status: e.target.value });
                                    await refresh();
                                    notify('Đã cập nhật tiến độ xử lý sự cố');
                                }
                                catch (err) {
                                    notify(err.message);
                                } } },
                                React.createElement("option", null, "M\u1EDBi"),
                                React.createElement("option", null, "\u0110ang x\u1EED l\u00FD"),
                                React.createElement("option", null, "Ch\u1EDD kh\u00E1ch x\u00E1c nh\u1EADn"),
                                React.createElement("option", null, "\u0110\u00E3 x\u1EED l\u00FD"))),
                        React.createElement("p", { className: "mt-3 whitespace-pre-wrap text-slate-700" }, x.note))),
                    !(overview.leads || []).some((x) => x.source === 'Báo cáo sự cố') && React.createElement("p", { className: "p-12 text-center text-slate-500" }, "Ch\u01B0a c\u00F3 b\u00E1o c\u00E1o s\u1EF1 c\u1ED1.")),
                React.createElement("footer", { className: "mt-8 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-5 text-xs text-slate-500" },
                    React.createElement("span", null,
                        "\u00A9 ",
                        date.getFullYear(),
                        " Nh\u00E0 tr\u1ECD An Nhi\u00EAn \u00B7 Qu\u1EA3n l\u00FD nh\u00E0 tr\u1ECD t\u1EADn t\u00E2m m\u1ED7i ng\u00E0y."),
                    React.createElement("span", null, "Th\u00F4ng tin nh\u00E0 tr\u1ECD \u0111\u01B0\u1EE3c c\u1EADp nh\u1EADt th\u01B0\u1EDDng xuy\u00EAn")))),
        toast && React.createElement("div", { role: "status", className: "fixed bottom-6 left-1/2 z-50 flex max-w-[90vw] -translate-x-1/2 items-center gap-3 rounded-xl bg-slate-900 px-5 py-4 text-white shadow-xl" },
            React.createElement(Icon, { name: "check", size: 18 }),
            toast),
        modal && React.createElement(Modal, { title: modal === 'kyc' ? 'Duyệt hồ sơ & CCCD khách thuê' : modal === 'workflow-handover' ? 'Bàn giao phòng và tài sản' : modal === 'workflow-meter' ? 'Chốt chỉ số trả phòng' : modal === 'workflow-inspection' ? 'Kiểm tra phòng trả' : modal === 'workflow-moveout' ? 'Báo trả phòng' : modal === 'transfer' ? 'Chuyển phòng' : modal === 'deposit' ? 'Nhận đặt cọc' : modal === 'lead-create' ? 'Thêm khách quan tâm' : modal === 'add' ? 'Thêm phòng mới' : modal === 'create' ? 'Tạo hợp đồng thuê phòng' : modal === 'room' ? `Chi tiết phòng ${selected.id}` : modal === 'contract' ? 'Hợp đồng thuê phòng' : modal === 'renew' ? 'Gia hạn hợp đồng' : modal === 'terminate' ? 'Thanh lý hợp đồng' : modal === 'notifications' ? 'Thông báo' : modal === 'invoice' ? 'Chi tiết hóa đơn' : modal === 'rates' ? (ratesRoomId ? `Đơn giá phòng ${ratesRoomId}` : 'Cập nhật đơn giá') : modal === 'profile' ? 'Thông tin chủ nhà' : modal === 'help' ? 'Trung tâm hỗ trợ' : 'Ảnh CCCD', wide: modal === 'kyc' || modal === 'zoom' || modal === 'invoice' || modal === 'contract' || modal === 'workflow-handover' || modal === 'workflow-meter' || modal === 'workflow-inspection', close: () => setModal(null) },
            modal === 'kyc' && React.createElement(React.Fragment, null,
                React.createElement("div", { className: "grid md:grid-cols-2" },
                    React.createElement("div", { className: "border-r border-slate-200 p-6" },
                        React.createElement(Badge, { tone: selected.isDemoImage ? 'amber' : selected.hasId ? 'green' : 'amber' }, selected.isDemoImage ? 'Ảnh minh họa — không phải CCCD' : selected.hasId ? 'Đã lưu hồ sơ' : 'Chưa có ảnh hồ sơ'),
                        React.createElement("h3", { className: "mb-6 mt-5 text-xl font-bold" }, selected.name || 'Chưa có tên người thuê'),
                        React.createElement("dl", { className: "space-y-5" }, [['Họ và tên', selected.name || '—'], ['Số điện thoại', selected.phone || '—'], ['Ngày sinh', selected.birth_date || '—'], ['Tuổi', selected.birth_date ? `${age} tuổi` : '—'], ['Phòng', `Phòng ${selected.id} · ${money(selected.rent)}/tháng`]].map(([k, v]) => React.createElement("div", { key: k },
                            React.createElement("dt", { className: "text-slate-500" }, k),
                            React.createElement("dd", { className: "mt-1 font-medium" }, v)))),
                        React.createElement("div", { className: `mt-6 rounded-lg p-3 font-medium ${underage ? 'bg-red-50 text-red-800' : 'bg-emerald-50 text-emerald-800'}` }, selected.birth_date ? (underage ? '⚠ Chưa đủ 18 tuổi' : '✓ Đủ 18 tuổi') : 'Ngày sinh chưa có trong hồ sơ')),
                    React.createElement("div", { className: "space-y-5 bg-slate-50 p-6" },
                        React.createElement("div", null,
                            React.createElement("h3", { className: "mb-2 font-semibold" }, "\u1EA2nh h\u1ED3 s\u01A1"),
                            idImageUrl ? React.createElement("button", { className: "block w-full cursor-zoom-in", onClick: () => window.open(idImageUrl, '_blank', 'noopener') },
                                React.createElement("img", { src: idImageUrl, alt: selected.isDemoImage ? 'Ảnh hồ sơ minh họa, không phải CCCD' : 'Ảnh hồ sơ', className: "w-full rounded-xl border border-slate-200 shadow-sm" })) : React.createElement("p", { className: "rounded-lg bg-white p-8 text-center text-slate-500" }, selected.hasId ? 'Đang tải ảnh hồ sơ…' : 'Chưa có ảnh hồ sơ trong cơ sở dữ liệu.'),
                            idBackImageUrl && React.createElement("div", null,
                                React.createElement("h4", { className: "mb-2 font-medium" }, "M\u1EB7t sau CCCD"),
                                React.createElement("button", { className: "block w-full cursor-zoom-in", onClick: () => window.open(idBackImageUrl, '_blank', 'noopener') },
                                    React.createElement("img", { src: idBackImageUrl, alt: "M\u1EB7t sau CCCD", className: "w-full rounded-xl border border-slate-200 shadow-sm" }))),
                            selected.isDemoImage && React.createElement("p", { className: "mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-900" }, "\u1EA2nh n\u00E0y ch\u1EC9 d\u00F9ng th\u1EED, kh\u00F4ng ph\u1EA3i gi\u1EA5y t\u1EDD th\u1EADt v\u00E0 kh\u00F4ng th\u1EC3 d\u00F9ng \u0111\u1EC3 duy\u1EC7t CCCD.")))),
                selected.contractStatus === 'Chờ xác minh' && React.createElement("div", { className: "flex flex-wrap justify-end gap-3 border-t border-slate-200 p-5" },
                    React.createElement("button", { className: `${secondary} text-red-700`, onClick: async () => { try {
                            await api('/api/admin/kyc-review', { contract: selected.contractId, action: 'reject' });
                            await refresh();
                            setModal(null);
                            notify('Đã xóa hồ sơ bị từ chối khỏi cơ sở dữ liệu');
                        }
                        catch (err) {
                            notify(err.message);
                        } } }, "T\u1EEB ch\u1ED1i v\u00E0 x\u00F3a h\u1ED3 s\u01A1"),
                    React.createElement("button", { className: primary, disabled: underage || !selected.hasId || selected.isDemoImage, title: underage ? 'Người thuê phải đủ 18 tuổi mới được duyệt' : selected.isDemoImage ? 'Ảnh minh họa không thể dùng để duyệt' : '', onClick: async () => { try {
                            await api('/api/admin/kyc-review', { contract: selected.contractId, action: 'approve' });
                            await refresh();
                            setModal(null);
                            notify('Đã duyệt hồ sơ');
                        }
                        catch (err) {
                            notify(err.message);
                        } } }, "Duy\u1EC7t CCCD"))),
            modal === 'rates' && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const d = Object.fromEntries(new FormData(e.currentTarget)); for (const k of Object.keys(d))
                    if (k !== 'room_id')
                        d[k] = Number(d[k]); try {
                    const result = await api('/api/admin/rates', d);
                    await refresh();
                    setModal(null);
                    setRatesRoomId('');
                    notify(`Đã cập nhật giá cho ${result.rooms_updated} phòng và ${result.invoices_updated} hóa đơn chưa thanh toán`);
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("input", { type: "hidden", name: "room_id", value: ratesRoomId }),
                React.createElement("p", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-800" },
                    ratesRoomId ? `Đơn giá áp dụng cho phòng ${ratesRoomId} và hóa đơn chưa thanh toán của phòng đó.` : 'Đơn giá mới áp dụng cho tất cả phòng và các hóa đơn chưa thanh toán.',
                    " H\u00F3a \u0111\u01A1n \u0111\u00E3 thanh to\u00E1n \u0111\u01B0\u1EE3c gi\u1EEF nguy\u00EAn."),
                [['Giá điện (đ/kWh)', 'electric_rate', defaultRates.electric_rate], ['Giá nước (đ/m³)', 'water_rate', defaultRates.water_rate], ['Wi‑Fi (đ/tháng)', 'internet_fee', defaultRates.internet_fee], ['Dịch vụ (đ/tháng)', 'service_fee', defaultRates.service_fee], ['Gửi xe (đ/tháng)', 'parking_fee', defaultRates.parking_fee]].map(([label, name, value]) => React.createElement("label", { className: "block", key: name },
                    label,
                    React.createElement("input", { required: true, type: "number", min: "0", step: "any", name: name, defaultValue: value || 0, className: `${input} mt-2 w-full` }))),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u \u0111\u01A1n gi\u00E1")),
            modal === 'invoice' && invoiceDetails && React.createElement("div", { className: "p-6" },
                React.createElement("div", { className: "mb-5 grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-2" },
                    React.createElement("p", null,
                        React.createElement("span", { className: "text-slate-500" }, "M\u00E3 h\u00F3a \u0111\u01A1n:"),
                        " ",
                        React.createElement("strong", null, invoiceDetails.invoice.id)),
                    React.createElement("p", null,
                        React.createElement("span", { className: "text-slate-500" }, "K\u1EF3:"),
                        " ",
                        React.createElement("strong", null, invoiceDetails.invoice.month)),
                    React.createElement("p", null,
                        React.createElement("span", { className: "text-slate-500" }, "Kh\u00E1ch thu\u00EA:"),
                        " ",
                        React.createElement("strong", null,
                            invoiceDetails.invoice.tenant,
                            " \u00B7 ph\u00F2ng ",
                            invoiceDetails.invoice.room_id)),
                    React.createElement("p", null,
                        React.createElement("span", { className: "text-slate-500" }, "H\u1EA1n thanh to\u00E1n:"),
                        " ",
                        React.createElement("strong", null, invoiceDetails.invoice.due))),
                React.createElement("div", { className: "overflow-x-auto rounded-xl border border-slate-200" },
                    React.createElement("table", { className: "w-full text-left" },
                        React.createElement("thead", { className: "bg-slate-50 text-xs text-slate-500" },
                            React.createElement("tr", null, ['Khoản phí', 'Số lượng', 'Đơn giá', 'Thành tiền'].map(h => React.createElement("th", { className: "px-4 py-3", key: h }, h)))),
                        React.createElement("tbody", null, invoiceDetails.lines.map((line) => React.createElement("tr", { key: line.name, className: "border-t border-slate-100" },
                            React.createElement("td", { className: "px-4 py-3 font-medium" }, line.name),
                            React.createElement("td", { className: "px-4 py-3" },
                                Number(line.qty).toLocaleString('vi-VN'),
                                " ",
                                line.unit),
                            React.createElement("td", { className: "px-4 py-3" }, money(Number(line.rate) || 0)),
                            React.createElement("td", { className: "px-4 py-3 font-semibold" }, money(Number(line.amount) || 0))))),
                        React.createElement("tfoot", { className: "border-t-2 border-slate-200" },
                            React.createElement("tr", null,
                                React.createElement("td", { colSpan: 3, className: "px-4 py-4 text-right font-semibold" }, "T\u1ED5ng c\u1ED9ng"),
                                React.createElement("td", { className: "px-4 py-4 font-bold text-teal-700" }, money(invoiceDetails.lines.reduce((sum, line) => sum + (Number(line.amount) || 0), 0)))))),
                    !invoiceDetails.lines.length && React.createElement("p", { className: "p-8 text-center text-slate-500" }, "H\u00F3a \u0111\u01A1n ch\u01B0a c\u00F3 chi ti\u1EBFt chi ph\u00ED.")),
                React.createElement("div", { className: "mt-5 flex flex-wrap items-center justify-between gap-3" },
                    React.createElement(Badge, { tone: invoiceDetails.invoice.status === 'Đã thanh toán' ? 'green' : 'amber' }, invoiceDetails.invoice.status),
                    invoiceDetails.invoice.status !== 'Đã thanh toán' && React.createElement("div", { className: "flex flex-wrap gap-2" },
                        React.createElement("button", { className: secondary, onClick: async () => { const amount = prompt('Số tiền nhận (có thể thu một phần):'); if (!amount)
                                return; try {
                                const r = await api('/api/admin/payment-record', { invoice: invoiceDetails.invoice.id, amount: Number(amount), method: 'Tiền mặt' });
                                await refresh();
                                notify(`Đã ghi thu; còn nợ ${money(r.balance)}`);
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "Ghi nh\u1EADn thu ti\u1EC1n"),
                        React.createElement("button", { className: secondary, onClick: async () => { const amount = prompt('Số tiền điều chỉnh (+/-):'); if (amount === null)
                                return; const reason = prompt('Lý do điều chỉnh:'); if (!reason)
                                return; try {
                                await api('/api/admin/adjustment', { invoice: invoiceDetails.invoice.id, amount: Number(amount), reason });
                                setInvoiceDetails(await api(`/api/admin/invoice-details?id=${encodeURIComponent(invoiceDetails.invoice.id)}`));
                                await refresh();
                                notify('Đã thêm dòng điều chỉnh có lý do');
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "Th\u00EAm \u0111i\u1EC1u ch\u1EC9nh")))),
            modal === 'workflow-handover' && workflowContract && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); const items = []; for (const asset of workflowData.assets.filter((x) => String(x.room_id) === String(workflowContract.room_id))) {
                    const photoFile = fd.get(`photo_${asset.id}`);
                    let photo = '';
                    if (photoFile?.size) {
                        photo = await new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.onerror = () => reject(new Error('Không đọc được ảnh')); reader.readAsDataURL(photoFile); });
                    }
                    items.push({ name: asset.name, condition: String(fd.get(`condition_${asset.id}`) || ''), classification: String(fd.get(`classification_${asset.id}`) || 'Bình thường'), expense: 0, ...(photo ? { photo } : {}) });
                } try {
                    await api('/api/admin/workflow/handover', { contract: workflowContract.id, electric: Number(fd.get('electric')), water: Number(fd.get('water')), note: fd.get('note'), items });
                    await refresh();
                    setModal(null);
                    notify('Đã lưu biên bản bàn giao. Hợp đồng có hiệu lực; ghi nhận tiền kỳ đầu trong mục Hóa đơn.');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("div", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-900" },
                    "B\u01B0\u1EDBc 3 \u00B7 ",
                    workflowContract.tenant,
                    " \u00B7 ph\u00F2ng ",
                    workflowContract.room_id,
                    ". Ch\u1ED1t \u0111\u1ED3ng h\u1ED3 v\u00E0 \u0111\u1ED1i chi\u1EBFu t\u1EEBng t\u00E0i s\u1EA3n c\u00F9ng kh\u00E1ch thu\u00EA."),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 \u0111i\u1EC7n ban \u0111\u1EA7u",
                        React.createElement("input", { required: true, name: "electric", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 n\u01B0\u1EDBc ban \u0111\u1EA7u",
                        React.createElement("input", { required: true, name: "water", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` }))),
                React.createElement("label", { className: "block" },
                    "Ghi ch\u00FA b\u00E0n giao",
                    React.createElement("textarea", { name: "note", rows: 2, className: `${input} mt-2 w-full` })),
                workflowData.assets.filter((x) => String(x.room_id) === String(workflowContract.room_id)).length === 0 ? React.createElement("p", { className: "rounded-lg border border-dashed border-slate-300 p-4 text-sm text-slate-500" }, "Ph\u00F2ng ch\u01B0a khai b\u00E1o t\u00E0i s\u1EA3n. C\u00F3 th\u1EC3 ti\u1EBFp t\u1EE5c b\u00E0n giao kh\u00F4ng k\u00E8m danh s\u00E1ch t\u00E0i s\u1EA3n.") : React.createElement("div", { className: "space-y-3" }, workflowData.assets.filter((x) => String(x.room_id) === String(workflowContract.room_id)).map((asset) => React.createElement("section", { key: asset.id, className: "space-y-3 rounded-xl border border-slate-200 p-4" },
                    React.createElement("h3", { className: "font-semibold" },
                        asset.name,
                        " \u00B7 s\u1ED1 l\u01B0\u1EE3ng ",
                        asset.quantity),
                    React.createElement("label", { className: "block text-sm" },
                        "Hi\u1EC7n tr\u1EA1ng l\u00FAc b\u00E0n giao",
                        React.createElement("input", { required: true, name: `condition_${asset.id}`, defaultValue: "\u0110\u00E3 ki\u1EC3m tra c\u00F9ng kh\u00E1ch", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block text-sm" },
                        "Ph\u00E2n lo\u1EA1i",
                        React.createElement("select", { name: `classification_${asset.id}`, className: `${input} mt-2 w-full` },
                            React.createElement("option", null, "B\u00ECnh th\u01B0\u1EDDng"),
                            React.createElement("option", null, "Hao m\u00F2n t\u1EF1 nhi\u00EAn"))),
                    React.createElement("label", { className: "block text-sm" },
                        "\u1EA2nh hi\u1EC7n tr\u1EA1ng (kh\u00F4ng b\u1EAFt bu\u1ED9c)",
                        React.createElement("input", { name: `photo_${asset.id}`, type: "file", accept: "image/jpeg,image/png,image/webp", className: `${input} mt-2 w-full text-xs` }))))),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u bi\u00EAn b\u1EA3n b\u00E0n giao")),
            modal === 'workflow-moveout' && workflowContract && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); const reported_at = String(fd.get('reported_at')), planned_date = String(fd.get('planned_date')); if (planned_date < reported_at) {
                    notify('Ngày dự kiến trả không được trước ngày khách thông báo.');
                    return;
                } try {
                    await api('/api/admin/workflow/moveout', { contract: workflowContract.id, reported_at, planned_date, note: fd.get('note') });
                    await refresh();
                    setModal(null);
                    notify('Đã ghi nhận lịch trả phòng. Hợp đồng vẫn hiệu lực đến ngày trả.');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("div", { className: "rounded-lg bg-amber-50 p-3 text-sm text-amber-900" },
                    "B\u01B0\u1EDBc 6 \u00B7 ",
                    workflowContract.tenant,
                    " \u00B7 ph\u00F2ng ",
                    workflowContract.room_id,
                    ". N\u1EBFu ng\u00E0y tr\u1EA3 \u1EDF t\u01B0\u01A1ng lai, h\u00F3a \u0111\u01A1n k\u1EF3 ti\u1EBFp theo v\u1EABn \u0111\u01B0\u1EE3c l\u1EADp b\u00ECnh th\u01B0\u1EDDng."),
                React.createElement("label", { className: "block" },
                    "Ng\u00E0y kh\u00E1ch th\u00F4ng b\u00E1o",
                    React.createElement("input", { required: true, name: "reported_at", type: "date", defaultValue: todayLocal, className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Ng\u00E0y d\u1EF1 ki\u1EBFn tr\u1EA3 ph\u00F2ng",
                    React.createElement("input", { required: true, name: "planned_date", type: "date", defaultValue: todayLocal, className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Ghi ch\u00FA",
                    React.createElement("textarea", { name: "note", rows: 2, className: `${input} mt-2 w-full` })),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u y\u00EAu c\u1EA7u tr\u1EA3 ph\u00F2ng")),
            modal === 'workflow-meter' && workflowContract && React.createElement("form", { className: "space-y-4 p-6", onSubmit: e => { e.preventDefault(); const fd = new FormData(e.currentTarget); const draft = { contract_id: workflowContract.contract_id, month: String(fd.get('month')), occupied_days: Number(fd.get('occupied_days')), electric: Number(fd.get('electric')), water: Number(fd.get('water')), note: String(fd.get('note') || '') }; setWorkflowCloseDraft(draft); setModal('workflow-inspection'); notify('Đã chốt chỉ số cuối. Tiếp tục kiểm tra tài sản và lập quyết toán.'); } },
                React.createElement("div", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-900" },
                    "B\u01B0\u1EDBc 7 \u00B7 ",
                    workflowContract.tenant,
                    " \u00B7 ph\u00F2ng ",
                    workflowContract.room_id,
                    " \u00B7 ng\u00E0y tr\u1EA3 ",
                    workflowContract.planned_date,
                    ". Nh\u1EADp ch\u1EC9 s\u1ED1 cu\u1ED1i v\u00E0 s\u1ED1 ng\u00E0y \u1EDF th\u00E1ng cu\u1ED1i."),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", null,
                        "K\u1EF3 ch\u1ED1t",
                        React.createElement("input", { required: true, name: "month", type: "month", defaultValue: workflowContract.planned_date?.slice(0, 7) || monthLocal, min: workflowContract.planned_date?.slice(0, 7), max: workflowContract.planned_date?.slice(0, 7), className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "S\u1ED1 ng\u00E0y \u1EDF th\u00E1ng cu\u1ED1i",
                        React.createElement("input", { required: true, name: "occupied_days", type: "number", min: "1", max: new Date(Number(workflowContract.planned_date?.slice(0, 4)), Number(workflowContract.planned_date?.slice(5, 7)), 0).getDate(), className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 \u0111i\u1EC7n cu\u1ED1i",
                        React.createElement("input", { required: true, name: "electric", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 n\u01B0\u1EDBc cu\u1ED1i",
                        React.createElement("input", { required: true, name: "water", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` }))),
                React.createElement("label", { className: "block" },
                    "Ghi ch\u00FA \u0111\u1ED1i so\u00E1t",
                    React.createElement("textarea", { name: "note", rows: 2, className: `${input} mt-2 w-full` })),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u ch\u1EC9 s\u1ED1, sang b\u01B0\u1EDBc 8")),
            modal === 'workflow-inspection' && workflowContract && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); if (!workflowCloseDraft || String(workflowCloseDraft.contract_id) !== String(workflowContract.contract_id)) {
                    notify('Chưa có số liệu đối soát. Mở lại bước chốt chỉ số cuối kỳ.');
                    setModal('workflow-meter');
                    return;
                } const fd = new FormData(e.currentTarget); const items = []; for (const asset of returnAssets) {
                    const photoFile = fd.get(`photo_${asset.id}`);
                    let photo = '';
                    if (photoFile?.size) {
                        photo = await new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.onerror = () => reject(new Error('Không đọc được ảnh')); reader.readAsDataURL(photoFile); });
                    }
                    items.push({ name: asset.name, condition: String(fd.get(`condition_${asset.id}`) || ''), classification: String(fd.get(`classification_${asset.id}`) || 'Bình thường'), expense: Number(fd.get(`expense_${asset.id}`) || 0), ...(photo ? { photo } : {}) });
                } try {
                    const result = await api('/api/admin/workflow/return-inspection', { contract: workflowContract.contract_id, month: workflowCloseDraft.month, occupied_days: workflowCloseDraft.occupied_days, electric: workflowCloseDraft.electric, water: workflowCloseDraft.water, items, note: workflowCloseDraft.note });
                    await refresh();
                    setWorkflowCloseDraft(null);
                    setModal(null);
                    notify(`Đã lưu biên bản trả phòng và hóa đơn quyết toán ${result.invoice}, tổng ${money(result.total)}`);
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("div", { className: "rounded-lg bg-amber-50 p-3 text-sm text-amber-900" },
                    "B\u01B0\u1EDBc 8 \u00B7 ",
                    workflowContract.tenant,
                    " \u00B7 ph\u00F2ng ",
                    workflowContract.room_id,
                    ". \u0110\u1ED1i chi\u1EBFu t\u00E0i s\u1EA3n v\u1EDBi bi\u00EAn b\u1EA3n b\u00E0n giao v\u00E0 \u0111\u00EDnh k\u00E8m \u1EA3nh n\u1EBFu c\u1EA7n. Ch\u1EC9 h\u01B0 h\u1ECFng do kh\u00E1ch ho\u1EB7c t\u00E0i s\u1EA3n m\u1EA5t m\u1EDBi \u0111\u01B0\u1EE3c t\u00EDnh ph\u00ED."),
                returnAssets.length === 0 ? React.createElement("p", { className: "rounded-lg border border-dashed border-slate-300 p-4 text-sm text-slate-500" }, "Ph\u00F2ng ch\u01B0a khai b\u00E1o t\u00E0i s\u1EA3n. C\u00F3 th\u1EC3 ti\u1EBFp t\u1EE5c v\u00E0 l\u01B0u bi\u00EAn b\u1EA3n kh\u00F4ng c\u00F3 t\u00E0i s\u1EA3n.") : React.createElement("div", { className: "space-y-3" }, returnAssets.map((asset) => React.createElement("section", { key: asset.id, className: "space-y-3 rounded-xl border border-slate-200 p-4" },
                    React.createElement("h3", { className: "font-semibold" },
                        asset.name,
                        " \u00B7 s\u1ED1 l\u01B0\u1EE3ng ",
                        asset.quantity),
                    React.createElement("label", { className: "block text-sm" },
                        "Hi\u1EC7n tr\u1EA1ng",
                        React.createElement("input", { required: true, name: `condition_${asset.id}`, defaultValue: "\u0110\u00E3 ki\u1EC3m tra c\u00F9ng kh\u00E1ch", className: `${input} mt-2 w-full` })),
                    React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                        React.createElement("label", { className: "block text-sm" },
                            "Ph\u00E2n lo\u1EA1i",
                            React.createElement("select", { name: `classification_${asset.id}`, className: `${input} mt-2 w-full` },
                                React.createElement("option", null, "B\u00ECnh th\u01B0\u1EDDng"),
                                React.createElement("option", null, "Hao m\u00F2n t\u1EF1 nhi\u00EAn"),
                                React.createElement("option", null, "H\u01B0 h\u1ECFng do kh\u00E1ch"),
                                React.createElement("option", null, "M\u1EA5t"))),
                        React.createElement("label", { className: "block text-sm" },
                            "Chi ph\u00ED ph\u00E1t sinh (\u0111)",
                            React.createElement("input", { name: `expense_${asset.id}`, type: "number", min: "0", defaultValue: "0", className: `${input} mt-2 w-full` }))),
                    React.createElement("label", { className: "block text-sm" },
                        "\u1EA2nh hi\u1EC7n tr\u1EA1ng (kh\u00F4ng b\u1EAFt bu\u1ED9c)",
                        React.createElement("input", { name: `photo_${asset.id}`, type: "file", accept: "image/jpeg,image/png,image/webp", className: `${input} mt-2 w-full text-xs` }))))),
                React.createElement("p", { className: "text-xs text-slate-500" }, "Ch\u1EC9 kho\u1EA3n h\u01B0 h\u1ECFng do kh\u00E1ch ho\u1EB7c t\u00E0i s\u1EA3n m\u1EA5t m\u1EDBi \u0111\u01B0\u1EE3c c\u1ED9ng v\u00E0o h\u00F3a \u0111\u01A1n quy\u1EBFt to\u00E1n."),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u ki\u1EC3m tra, l\u1EADp h\u00F3a \u0111\u01A1n quy\u1EBFt to\u00E1n")),
            modal === 'zoom' && React.createElement("div", { className: "p-8" },
                React.createElement("p", { className: "text-center text-slate-500" }, "\u1EA2nh CCCD trong h\u1ED3 s\u01A1 kh\u00E1ch thu\u00EA."),
                React.createElement("button", { className: `${secondary} mt-4`, onClick: () => setModal('kyc') }, "Quay l\u1EA1i h\u1ED3 s\u01A1")),
            modal === 'add' && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const d = Object.fromEntries(new FormData(e.currentTarget)); try {
                    await api('/api/admin/rooms', d);
                    await refresh();
                    setModal(null);
                    notify('Đã lưu thông tin phòng');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("label", { className: "block" },
                    "C\u01A1 s\u1EDF / d\u00E3y",
                    React.createElement("input", { required: true, name: "building", defaultValue: overview.buildings?.[0]?.building || 'Dãy 1', className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "S\u1ED1 ph\u00F2ng",
                    React.createElement("input", { required: true, name: "id", className: `${input} mt-2 w-full`, placeholder: "V\u00ED d\u1EE5: 309" })),
                React.createElement("label", { className: "block" },
                    "T\u1EA7ng",
                    React.createElement("input", { name: "floor", type: "number", min: "0", className: `${input} mt-2 w-full`, placeholder: "T\u1EA7ng" })),
                React.createElement("label", { className: "block" },
                    "Di\u1EC7n t\u00EDch (m\u00B2)",
                    React.createElement("input", { name: "size", type: "number", min: "0", step: "0.1", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Gi\u00E1 thu\u00EA / th\u00E1ng (\u0111)",
                    React.createElement("input", { required: true, name: "rent", type: "number", min: "0", className: `${input} mt-2 w-full` })),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u ph\u00F2ng")),
            modal === 'transfer' && workflowContract && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); try {
                    await api('/api/admin/transfer', { contract: workflowContract.id, room_id: fd.get('room_id'), transferred_at: fd.get('transferred_at'), old_electric: Number(fd.get('old_electric')), old_water: Number(fd.get('old_water')), new_electric: Number(fd.get('new_electric')), new_water: Number(fd.get('new_water')), note: fd.get('note') });
                    await refresh();
                    setModal(null);
                    notify('Đã lưu biên bản chuyển phòng và các chỉ số công-tơ');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("div", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-900" },
                    "Kh\u00E1ch ",
                    workflowContract.tenant,
                    " \u00B7 ph\u00F2ng hi\u1EC7n t\u1EA1i ",
                    workflowContract.room_id,
                    ". \u0110\u1EC3 kh\u00F4ng g\u1ED9p sai ti\u1EC1n \u0111i\u1EC7n n\u01B0\u1EDBc gi\u1EEFa hai ph\u00F2ng, chuy\u1EC3n v\u00E0o ng\u00E0y \u0111\u1EA7u th\u00E1ng v\u00E0 thanh to\u00E1n c\u00E1c h\u00F3a \u0111\u01A1n c\u00F2n n\u1EE3 tr\u01B0\u1EDBc."),
                React.createElement("label", { className: "block" },
                    "Ph\u00F2ng m\u1EDBi",
                    React.createElement("select", { required: true, name: "room_id", className: `${input} mt-2 w-full` },
                        React.createElement("option", { value: "" }, "Ch\u1ECDn ph\u00F2ng tr\u1ED1ng"),
                        rooms.filter((r) => r.status === 'empty').map((r) => React.createElement("option", { key: r.id, value: r.id },
                            "Ph\u00F2ng ",
                            r.id,
                            " \u00B7 ",
                            money(r.rent),
                            "/th\u00E1ng")))),
                React.createElement("label", { className: "block" },
                    "Ng\u00E0y chuy\u1EC3n (ng\u00E0y \u0111\u1EA7u th\u00E1ng)",
                    React.createElement("input", { required: true, name: "transferred_at", type: "date", defaultValue: `${monthLocal}-01`, className: `${input} mt-2 w-full` })),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 \u0111i\u1EC7n cu\u1ED1i ph\u00F2ng c\u0169",
                        React.createElement("input", { required: true, name: "old_electric", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 n\u01B0\u1EDBc cu\u1ED1i ph\u00F2ng c\u0169",
                        React.createElement("input", { required: true, name: "old_water", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 \u0111i\u1EC7n \u0111\u1EA7u ph\u00F2ng m\u1EDBi",
                        React.createElement("input", { required: true, name: "new_electric", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` })),
                    React.createElement("label", null,
                        "Ch\u1EC9 s\u1ED1 n\u01B0\u1EDBc \u0111\u1EA7u ph\u00F2ng m\u1EDBi",
                        React.createElement("input", { required: true, name: "new_water", type: "number", min: "0", step: "any", className: `${input} mt-2 w-full` }))),
                React.createElement("label", { className: "block" },
                    "Ghi ch\u00FA / th\u1ECFa thu\u1EADn ph\u1EE5 l\u1EE5c",
                    React.createElement("textarea", { name: "note", rows: 2, className: `${input} mt-2 w-full` })),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u chuy\u1EC3n ph\u00F2ng"),
                React.createElement("section", { className: "border-t border-slate-200 pt-4" },
                    React.createElement("h3", { className: "font-semibold" }, "L\u1ECBch s\u1EED chuy\u1EC3n ph\u00F2ng"),
                    workflowData.transfers.filter((x) => String(x.contract_id) === String(workflowContract.id)).map((x) => React.createElement("p", { key: x.id, className: "mt-2 text-sm text-slate-600" },
                        x.transferred_at,
                        ": ph\u00F2ng ",
                        x.from_room_id,
                        " \u2192 ",
                        x.to_room_id,
                        x.note ? ` · ${x.note}` : '')),
                    !workflowData.transfers.some((x) => String(x.contract_id) === String(workflowContract.id)) && React.createElement("p", { className: "mt-2 text-sm text-slate-500" }, "Ch\u01B0a c\u00F3 l\u1EA7n chuy\u1EC3n ph\u00F2ng."))),
            modal === 'lead-create' && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); try {
                    await api('/api/admin/leads', { action: 'create', name: fd.get('name'), phone: fd.get('phone'), email: fd.get('email'), room_id: fd.get('room_id'), contact_date: fd.get('contact_date'), status: 'Mới tiếp nhận', source: 'Khách hỏi thuê', note: fd.get('note') });
                    await refresh();
                    setModal(null);
                    notify('Đã thêm khách quan tâm');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("label", { className: "block" },
                    "H\u1ECD t\u00EAn kh\u00E1ch",
                    React.createElement("input", { required: true, name: "name", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "S\u1ED1 \u0111i\u1EC7n tho\u1EA1i",
                    React.createElement("input", { required: true, name: "phone", type: "tel", inputMode: "numeric", pattern: "0[0-9]{9}", maxLength: 10, placeholder: "0912345678", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Email",
                    React.createElement("input", { name: "email", type: "email", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Ph\u00F2ng kh\u00E1ch quan t\u00E2m",
                    React.createElement("select", { name: "room_id", className: `${input} mt-2 w-full` },
                        React.createElement("option", { value: "" }, "Ch\u01B0a ch\u1ECDn"),
                        rooms.filter(r => r.status === 'empty').map(r => React.createElement("option", { key: r.id, value: r.id },
                            "Ph\u00F2ng ",
                            r.id,
                            " \u00B7 ",
                            money(r.rent),
                            "/th\u00E1ng")))),
                React.createElement("label", { className: "block" },
                    "L\u1ECBch li\u00EAn h\u1EC7 / xem ph\u00F2ng",
                    React.createElement("input", { name: "contact_date", type: "datetime-local", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Nhu c\u1EA7u v\u00E0 ghi ch\u00FA",
                    React.createElement("textarea", { name: "note", rows: 3, className: `${input} mt-2 w-full`, placeholder: "Ng\u00E2n s\u00E1ch, ng\u00E0y mu\u1ED1n chuy\u1EC3n v\u00E0o, s\u1ED1 ng\u01B0\u1EDDi \u1EDF\u2026" })),
                React.createElement("button", { className: `${primary} w-full` }, "L\u01B0u kh\u00E1ch quan t\u00E2m")),
            modal === 'deposit' && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); try {
                    await api('/api/admin/workflow/deposit', { room_id: selected.id, tenant_name: fd.get('tenant_name'), phone: fd.get('phone'), expected_move_in: fd.get('expected_move_in'), amount: Number(fd.get('amount')), ...(workflowLead ? { lead_id: workflowLead.id } : {}) });
                    await refresh();
                    setModal(null);
                    setWorkflowLead(null);
                    notify(`Đã nhận cọc và giữ phòng ${selected.id}`);
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement("div", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-900" },
                    "Ph\u00F2ng ",
                    selected.id,
                    " \u00B7 ",
                    selected.building,
                    " \u00B7 ",
                    money(selected.rent),
                    "/th\u00E1ng. Ph\u00F2ng s\u1EBD \u0111\u01B0\u1EE3c gi\u1EEF sau khi ghi nh\u1EADn ti\u1EC1n c\u1ECDc th\u1EF1c nh\u1EADn."),
                React.createElement("label", { className: "block" },
                    "T\u00EAn ng\u01B0\u1EDDi \u0111\u1EB7t c\u1ECDc",
                    React.createElement("input", { required: true, name: "tenant_name", defaultValue: workflowLead?.name || '', className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "S\u1ED1 \u0111i\u1EC7n tho\u1EA1i",
                    React.createElement("input", { required: true, name: "phone", type: "tel", inputMode: "numeric", pattern: "0[0-9]{9}", maxLength: 10, title: "Nh\u1EADp \u0111\u1EE7 10 ch\u1EEF s\u1ED1, b\u1EAFt \u0111\u1EA7u b\u1EB1ng 0.", placeholder: "0912345678", defaultValue: workflowLead?.phone || '', className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "Ng\u00E0y d\u1EF1 ki\u1EBFn v\u00E0o \u1EDF",
                    React.createElement("input", { required: true, name: "expected_move_in", type: "date", min: todayLocal, defaultValue: todayLocal, className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block" },
                    "S\u1ED1 ti\u1EC1n \u0111\u00E3 nh\u1EADn",
                    React.createElement("input", { required: true, name: "amount", type: "number", min: "1", className: `${input} mt-2 w-full` })),
                React.createElement("button", { className: `${primary} w-full` }, "Ghi nh\u1EADn c\u1ECDc & gi\u1EEF ph\u00F2ng")),
            modal === 'create' && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); setContractFormError(''); const d = Object.fromEntries(new FormData(e.currentTarget)); const file = d.id_image_file; const backFile = d.id_image_back_file; if (!file?.size || !frontIdCaptured || !backFile?.size || !backIdCaptured) {
                    notify('Cần chụp cả mặt trước và mặt sau CCCD trước khi tạo hợp đồng.');
                    return;
                } try {
                    d.id = `HD-${date.getFullYear()}-${selected.id}-${Date.now().toString().slice(-6)}`;
                    d.rent = String(selected.rent);
                    d.id_image = await compressIdImage(file);
                    d.id_image_back = await compressIdImage(backFile);
                    delete d.id_image_file;
                    delete d.id_image_back_file;
                    d.identity_source = idExtractionMethod;
                    const agreement = { landlord_name: d.landlord_name, landlord_birth_date: d.landlord_birth_date, landlord_address: d.landlord_address, landlord_id_number: d.landlord_id_number, landlord_id_issue_date: d.landlord_id_issue_date, landlord_id_issue_place: d.landlord_id_issue_place, landlord_phone: d.landlord_phone, tenant_address: d.tenant_address, tenant_id_number: d.tenant_id_number, tenant_gender: d.tenant_gender, tenant_nationality: d.tenant_nationality, tenant_id_issue_date: d.tenant_id_issue_date, tenant_id_issue_place: d.tenant_id_issue_place, rental_address: d.rental_address, payment_method: d.payment_method };
                    const account = await api('/api/admin/contracts', { ...d, workflow: true, electronic: true, agreement, term_months: Number(d.term_months || 12), cycle_months: Number(d.cycle_months || 1), occupants: Number(d.occupants || 1), rent_basis: d.rent_basis || 'Theo ngày thực tế', room_id: selected.id });
                    setContractDocument(null);
                    setContractLoadError('');
                    setLandlordSignature('');
                    setLandlordConsent(false);
                    setSelected({ ...selected, contractId: d.id });
                    setModal('contract');
                    let electronicDocument;
                    try {
                        electronicDocument = await api(`/api/admin/contract-document?contract=${encodeURIComponent(d.id)}`);
                    }
                    catch (loadError) {
                        if (!String(loadError.message).includes('Chưa có bản hợp đồng điện tử'))
                            throw loadError;
                        await api('/api/admin/contract-document/create', { contract: d.id, agreement });
                        electronicDocument = await api(`/api/admin/contract-document?contract=${encodeURIComponent(d.id)}`);
                    }
                    setContractDocument(electronicDocument);
                    refresh().catch((err) => notify(`Đã tạo hợp đồng nhưng chưa tải mới danh sách: ${err.message}`));
                    notify(`Đã tạo hợp đồng. Tài khoản: ${account.tenant_username} · mật khẩu mặc định: ${account.tenant_default_password}. Ký điện tử để gửi khách.`);
                }
                catch (err) {
                    setContractFormError(err.message);
                    setContractLoadError(err.message);
                    try {
                        const fresh = await api('/api/admin/overview');
                        const existing = (fresh.contracts || []).find((c) => String(c.room_id) === String(selected.id) && ['Chờ ký chủ trọ', 'Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(c.status));
                        if (existing) {
                            await openContract(existing);
                            notify('Hợp đồng đã được tạo trước đó; đã mở lại bản hợp đồng để tiếp tục ký.');
                        }
                        else
                            notify(err.message);
                    }
                    catch {
                        notify(err.message);
                    }
                } } },
                React.createElement("section", { className: "space-y-3 rounded-xl border border-teal-200 bg-teal-50 p-4" },
                    React.createElement("h3", { className: "font-semibold text-teal-950" }, "B\u01B0\u1EDBc 1 \u00B7 Ch\u1EE5p CCCD \u0111\u1EC3 b\u1EAFt \u0111\u1EA7u"),
                    React.createElement("p", { className: "text-sm text-teal-900" }, "B\u1EAFt bu\u1ED9c ch\u1EE5p m\u1EB7t tr\u01B0\u1EDBc CCCD. C\u00E1c tr\u01B0\u1EDDng h\u1EE3p \u0111\u1ED3ng s\u1EBD \u0111\u01B0\u1EE3c m\u1EDF sau khi b\u1EA1n ch\u1ECDn \u1EA3nh n\u00E0y."),
                    React.createElement("label", { className: "block font-medium" },
                        "\u1EA2nh m\u1EB7t tr\u01B0\u1EDBc CCCD (b\u1EAFt bu\u1ED9c)",
                        React.createElement("input", { required: true, name: "id_image_file", type: "file", accept: "image/*", capture: "environment", onChange: e => { const file = e.currentTarget.files?.[0]; setFrontIdCaptured(!!file); setFrontIdPreview(file ? URL.createObjectURL(file) : ''); scanTenantId(file, 'front'); }, className: `${input} mt-2 w-full` })),
                    frontIdPreview && React.createElement("img", { src: frontIdPreview, alt: "Xem tr\u01B0\u1EDBc m\u1EB7t tr\u01B0\u1EDBc CCCD", className: "max-h-64 w-full rounded-lg border object-contain bg-white" }),
                    React.createElement("label", { className: "block text-sm" },
                        "\u1EA2nh m\u1EB7t sau CCCD (b\u1EAFt bu\u1ED9c)",
                        React.createElement("input", { required: true, name: "id_image_back_file", type: "file", accept: "image/*", capture: "environment", disabled: !frontIdCaptured, onChange: e => { const file = e.currentTarget.files?.[0]; setBackIdCaptured(!!file); setBackIdPreview(file ? URL.createObjectURL(file) : ''); scanTenantId(file, 'back'); }, className: `${input} mt-2 w-full` })),
                    backIdPreview && React.createElement("img", { src: backIdPreview, alt: "Xem tr\u01B0\u1EDBc m\u1EB7t sau CCCD", className: "max-h-64 w-full rounded-lg border object-contain bg-white" }),
                    idScanStatus && React.createElement("div", { role: "status", className: "rounded-lg bg-white p-3 text-sm text-sky-900" },
                        React.createElement("p", null, idScanStatus),
                        idValidationWarnings.length > 0 && React.createElement("ul", { role: "alert", className: "mt-2 list-disc pl-5 text-red-700" }, idValidationWarnings.map(warning => React.createElement("li", { key: warning }, warning))),
                        React.createElement("button", { type: "button", className: "mt-2 underline", disabled: !lastScannedIdFile, onClick: () => scanTenantId(lastScannedIdFile || undefined, lastScannedIdSide) }, "Qu\u00E9t l\u1EA1i \u1EA3nh CCCD")),
                    React.createElement("p", { className: "text-xs text-slate-600" }, "M\u1EB7t tr\u01B0\u1EDBc d\u00F9ng \u0111\u1EC3 \u0111\u1ECDc QR v\u00E0 th\u00F4ng tin c\u00E1 nh\u00E2n; m\u1EB7t sau d\u00F9ng \u0111\u1EC3 \u0111\u1ECDc ng\u00E0y c\u1EA5p, n\u01A1i c\u1EA5p. OCR c\u00F3 th\u1EC3 kh\u00F4ng nh\u1EADn \u0111\u01B0\u1EE3c \u1EA3nh b\u1ECB xoay, m\u1EDD ho\u1EB7c l\u00F3a. Hai \u1EA3nh ch\u1EC9 \u0111\u01B0\u1EE3c g\u1EEDi l\u00EAn m\u00E1y ch\u1EE7 khi x\u00E1c nh\u1EADn; h\u00E3y \u0111\u1ED1i chi\u1EBFu v\u1EDBi CCCD b\u1EA3n g\u1ED1c.")),
                !frontIdCaptured && React.createElement("p", { className: "rounded-lg bg-amber-50 p-3 text-sm text-amber-900" }, "Ch\u1EE5p ho\u1EB7c ch\u1ECDn \u1EA3nh m\u1EB7t tr\u01B0\u1EDBc CCCD \u0111\u1EC3 m\u1EDF c\u00E1c b\u01B0\u1EDBc ti\u1EBFp theo."),
                React.createElement("fieldset", { disabled: !frontIdCaptured, className: "space-y-4 border-0 p-0" },
                    React.createElement("p", null,
                        "Ph\u00F2ng ",
                        selected.id,
                        " \u00B7 ",
                        money(selected.rent),
                        "/th\u00E1ng"),
                    contractFormError && React.createElement("p", { role: "alert", className: "rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800" },
                        "Ch\u01B0a t\u1EA1o \u0111\u01B0\u1EE3c h\u1EE3p \u0111\u1ED3ng: ",
                        contractFormError),
                    React.createElement("label", { className: "block" },
                        "H\u1ECD t\u00EAn kh\u00E1ch thu\u00EA",
                        React.createElement("input", { required: true, name: "tenant", defaultValue: selectedRoomDeposit?.tenant_name || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "S\u1ED1 \u0111i\u1EC7n tho\u1EA1i",
                        React.createElement("input", { required: true, name: "phone", type: "tel", inputMode: "numeric", pattern: "0[0-9]{9}", maxLength: 10, title: "Nh\u1EADp \u0111\u1EE7 10 ch\u1EEF s\u1ED1, b\u1EAFt \u0111\u1EA7u b\u1EB1ng 0.", placeholder: "0912345678", defaultValue: selectedRoomDeposit?.phone || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Email",
                        React.createElement("input", { name: "email", type: "email", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y sinh",
                        React.createElement("input", { required: true, name: "birth_date", type: "date", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y b\u1EAFt \u0111\u1EA7u",
                        React.createElement("input", { required: true, name: "start_date", type: "date", defaultValue: selectedRoomDeposit?.expected_move_in || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y k\u1EBFt th\u00FAc",
                        React.createElement("input", { name: "end_date", type: "date", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Th\u1EDDi h\u1EA1n (th\u00E1ng)",
                        React.createElement("input", { name: "term_months", type: "number", min: "1", defaultValue: "12", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Chu k\u1EF3 thu (th\u00E1ng)",
                        React.createElement("input", { name: "cycle_months", type: "number", min: "1", defaultValue: "1", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "S\u1ED1 ng\u01B0\u1EDDi \u1EDF",
                        React.createElement("input", { name: "occupants", type: "number", min: "1", defaultValue: "1", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "C\u00E1ch t\u00EDnh k\u1EF3 l\u1EBB",
                        React.createElement("select", { name: "rent_basis", className: `${input} mt-2 w-full` },
                            React.createElement("option", null, "Theo ng\u00E0y th\u1EF1c t\u1EBF"),
                            React.createElement("option", null, "Chia 30 ng\u00E0y"))),
                    React.createElement("label", { className: "block" },
                        "Ti\u1EC1n c\u1ECDc",
                        React.createElement("input", { name: "deposit", type: "number", min: "0", defaultValue: String(selectedRoomDeposit?.amount || selected.deposit || 0), className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y \u0111\u00F3ng ti\u1EC1n",
                        React.createElement("input", { name: "due_day", type: "number", min: "1", max: "28", defaultValue: "5", className: `${input} mt-2 w-full` })),
                    React.createElement("h3", { className: "border-t pt-4 font-semibold" }, "Th\u00F4ng tin b\u00EAn cho thu\u00EA theo m\u1EABu h\u1EE3p \u0111\u1ED3ng"),
                    React.createElement("label", { className: "block" },
                        "H\u1ECD t\u00EAn b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_name", defaultValue: landlordProfile.landlord_name || user?.name || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y sinh b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_birth_date", type: "date", defaultValue: landlordProfile.landlord_birth_date || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "\u0110\u1ECBa ch\u1EC9 b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_address", defaultValue: landlordProfile.landlord_address || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "S\u1ED1 CCCD b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_id_number", defaultValue: landlordProfile.landlord_id_number || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y c\u1EA5p CCCD b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_id_issue_date", type: "date", defaultValue: landlordProfile.landlord_id_issue_date || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "N\u01A1i c\u1EA5p CCCD b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_id_issue_place", defaultValue: landlordProfile.landlord_id_issue_place || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "\u0110i\u1EC7n tho\u1EA1i b\u00EAn cho thu\u00EA",
                        React.createElement("input", { required: true, name: "landlord_phone", type: "tel", inputMode: "numeric", pattern: "0[0-9]{9}", maxLength: 10, title: "Nh\u1EADp \u0111\u1EE7 10 ch\u1EEF s\u1ED1, b\u1EAFt \u0111\u1EA7u b\u1EB1ng 0.", placeholder: "0912345678", defaultValue: landlordProfile.landlord_phone || '', className: `${input} mt-2 w-full` })),
                    React.createElement("h3", { className: "border-t pt-4 font-semibold" }, "Th\u00F4ng tin b\u1ED5 sung cho h\u1EE3p \u0111\u1ED3ng"),
                    React.createElement("label", { className: "block" },
                        "\u0110\u1ECBa ch\u1EC9 nh\u00E0 tr\u1ECD",
                        React.createElement("input", { required: true, name: "rental_address", defaultValue: landlordProfile.rental_address || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "\u0110\u1ECBa ch\u1EC9 th\u01B0\u1EDDng tr\u00FA kh\u00E1ch thu\u00EA",
                        React.createElement("input", { required: true, name: "tenant_address", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Gi\u1EDBi t\u00EDnh",
                        React.createElement("input", { name: "tenant_gender", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Qu\u1ED1c t\u1ECBch",
                        React.createElement("input", { required: true, name: "tenant_nationality", defaultValue: "Vi\u1EC7t Nam", placeholder: "Vi\u1EC7t Nam", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "S\u1ED1 CCCD kh\u00E1ch thu\u00EA",
                        React.createElement("input", { required: true, name: "tenant_id_number", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "tenant_id_issue_date", type: "date", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "N\u01A1i c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "tenant_id_issue_place", defaultValue: "C\u1EE5c C\u1EA3nh s\u00E1t qu\u1EA3n l\u00FD h\u00E0nh ch\u00EDnh v\u1EC1 tr\u1EADt t\u1EF1 x\u00E3 h\u1ED9i", className: `${input} mt-2 w-full` }),
                        React.createElement("span", { className: "text-xs text-slate-500" }, "Gi\u00E1 tr\u1ECB m\u1EB7c \u0111\u1ECBnh cho m\u1EABu CCCD g\u1EAFn chip; h\u00E3y \u0111\u1ED1i chi\u1EBFu m\u1EB7t sau v\u00E0 s\u1EEDa n\u1EBFu th\u1EBB ghi kh\u00E1c.")),
                    React.createElement("label", { className: "block" },
                        "Ph\u01B0\u01A1ng th\u1EE9c thanh to\u00E1n",
                        React.createElement("select", { required: true, name: "payment_method", className: `${input} mt-2 w-full` },
                            React.createElement("option", { value: "" }, "Ch\u1ECDn ph\u01B0\u01A1ng th\u1EE9c"),
                            React.createElement("option", null, "Chuy\u1EC3n kho\u1EA3n"),
                            React.createElement("option", null, "Ti\u1EC1n m\u1EB7t"),
                            React.createElement("option", null, "Chuy\u1EC3n kho\u1EA3n ho\u1EB7c ti\u1EC1n m\u1EB7t")))),
                React.createElement("input", { type: "hidden", name: "identity_source", value: idExtractionMethod }),
                React.createElement("label", { className: "flex gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm" },
                    React.createElement("input", { required: true, type: "checkbox", name: "identity_confirmed" }),
                    React.createElement("span", null, "T\u00F4i \u0111\u00E3 \u0111\u1ED1i chi\u1EBFu t\u1EEBng m\u1EE5c (h\u1ECD t\u00EAn, s\u1ED1 CCCD, ng\u00E0y sinh, gi\u1EDBi t\u00EDnh, qu\u1ED1c t\u1ECBch, \u0111\u1ECBa ch\u1EC9, ng\u00E0y v\u00E0 n\u01A1i c\u1EA5p) v\u1EDBi th\u1EBB g\u1ED1c c\u00F9ng kh\u00E1ch thu\u00EA. T\u00F4i x\u00E1c nh\u1EADn c\u00E1c th\u00F4ng tin trong h\u1EE3p \u0111\u1ED3ng kh\u1EDBp v\u1EDBi th\u1EBB.")),
                React.createElement("label", { className: "flex gap-2 text-sm" },
                    React.createElement("input", { required: true, type: "checkbox", name: "id_data_consent" }),
                    React.createElement("span", null, "Kh\u00E1ch thu\u00EA \u0111\u1ED3ng \u00FD s\u1EED d\u1EE5ng \u1EA3nh CCCD v\u00E0 th\u00F4ng tin c\u00E1 nh\u00E2n \u0111\u1EC3 l\u1EADp, k\u00FD v\u00E0 l\u01B0u h\u1EE3p \u0111\u1ED3ng thu\u00EA.")),
                React.createElement("button", { disabled: !frontIdCaptured || !backIdCaptured, className: `${primary} w-full` }, "T\u1EA1o h\u1EE3p \u0111\u1ED3ng ch\u1EDD k\u00FD")),
            modal === 'room' && React.createElement("div", { className: "space-y-5 p-6" },
                React.createElement(Badge, { tone: "green" }, selected.status === 'empty' ? 'Phòng trống' : selected.status === 'pending' ? 'Đặt cọc / chờ bàn giao' : 'Đang thuê'),
                React.createElement("h3", { className: "text-xl font-bold" }, selected.name || 'Phòng trống'),
                React.createElement("p", null,
                    "T\u1EA7ng ",
                    selected.floor,
                    " \u00B7 ",
                    selected.area,
                    " m\u00B2"),
                React.createElement("p", null,
                    "Gi\u00E1 thu\u00EA: ",
                    React.createElement("strong", null,
                        money(selected.rent),
                        "/th\u00E1ng")),
                React.createElement("div", { className: "flex flex-wrap gap-3" },
                    React.createElement("button", { className: primary, onClick: () => { if (selected.contractId)
                            openContract({ id: selected.contractId, contractId: selected.contractId, room_id: selected.id });
                        else {
                            setFrontIdCaptured(false);
                            setBackIdCaptured(false);
                            setFrontIdPreview('');
                            setBackIdPreview('');
                            setIdExtractionMethod('manual');
                            setIdScanStatus('');
                            setLastScannedIdFile(null);
                            setModal('create');
                        } } }, selected.contractId ? 'Hợp đồng điện tử' : 'Tạo hợp đồng điện tử'),
                    selectedRoomDeposit && React.createElement("div", { className: "w-full rounded-lg bg-amber-50 p-3 text-sm text-amber-900" },
                        React.createElement("p", null,
                            "\u0110\u00E3 c\u1ECDc ",
                            money(selectedRoomDeposit.amount),
                            " \u00B7 ",
                            selectedRoomDeposit.tenant_name,
                            " \u00B7 ",
                            selectedRoomDeposit.phone,
                            ". T\u1EA1o h\u1EE3p \u0111\u1ED3ng \u0111\u1EC3 ti\u1EBFp t\u1EE5c."),
                        React.createElement("button", { className: "mt-2 min-h-9 text-xs font-semibold text-red-700 underline", onClick: async () => { if (!window.confirm(`Hủy phiếu cọc và ghi nhận hoàn ${money(Number(selectedRoomDeposit.amount))} cho khách?`))
                                return; try {
                                await api('/api/admin/workflow/deposit-cancel', { deposit_id: selectedRoomDeposit.id });
                                await refresh();
                                notify('Đã hủy phiếu và ghi nhận hoàn cọc');
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "H\u1EE7y \u0111\u1EB7t c\u1ECDc / ho\u00E0n ti\u1EC1n")),
                    selected.status === 'empty' && React.createElement("button", { className: secondary, onClick: () => { setWorkflowLead(null); setModal('deposit'); } }, "Nh\u1EADn \u0111\u1EB7t c\u1ECDc"),
                    React.createElement("section", { className: "w-full space-y-3 rounded-xl border border-slate-200 p-4" },
                        React.createElement("div", null,
                            React.createElement("h4", { className: "font-semibold" }, "N\u1ED9i th\u1EA5t c\u00F3 s\u1EB5n trong ph\u00F2ng"),
                            React.createElement("p", { className: "mt-1 text-sm text-slate-500" }, "Ch\u1ECDn nh\u1EEFng t\u00E0i s\u1EA3n th\u1EF1c t\u1EBF s\u1EBD \u0111\u01B0\u1EE3c ki\u1EC3m k\u00EA khi b\u00E0n giao.")),
                        React.createElement("div", { className: "grid gap-2 sm:grid-cols-2" }, roomAssetOptions.map((name) => React.createElement("label", { key: name, className: "flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-sm" },
                            React.createElement("input", { type: "checkbox", checked: roomAssetSelection.includes(name), onChange: e => setRoomAssetSelection(prev => e.target.checked ? [...prev, name] : prev.filter(x => x !== name)) }),
                            name))),
                        React.createElement("div", { className: "flex gap-2" },
                            React.createElement("input", { value: customRoomAsset, onChange: e => setCustomRoomAsset(e.target.value), className: `${input} min-w-0 flex-1`, placeholder: "Th\u00EAm n\u1ED9i th\u1EA5t kh\u00E1c" }),
                            React.createElement("button", { type: "button", className: secondary, onClick: () => { const name = customRoomAsset.trim(); if (name && !roomAssetSelection.some(x => x.toLocaleLowerCase('vi-VN') === name.toLocaleLowerCase('vi-VN')))
                                    setRoomAssetSelection(prev => [...prev, name]); setCustomRoomAsset(''); } }, "Th\u00EAm")),
                        React.createElement("button", { type: "button", className: secondary, disabled: roomAssetSaving, onClick: saveRoomAssets }, roomAssetSaving ? 'Đang lưu…' : 'Lưu danh sách nội thất')),
                    React.createElement("button", { className: secondary, onClick: () => { setModal(null); navigate('utilities'); setSearch(String(selected.id)); } }, "\u0110i\u1EC7n n\u01B0\u1EDBc"),
                    React.createElement("button", { className: secondary, onClick: () => { setRatesRoomId(String(selected.id)); setModal('rates'); } }, "\u0110\u01A1n gi\u00E1 ph\u00F2ng"))),
            modal === 'contract' && !contractDocument && React.createElement("div", { className: "space-y-4 p-6" }, contractLoadError ? React.createElement(React.Fragment, null,
                React.createElement("p", { role: "alert", className: "rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800" },
                    "H\u1EE3p \u0111\u1ED3ng \u0111\u00E3 \u0111\u01B0\u1EE3c t\u1EA1o nh\u01B0ng ch\u01B0a t\u1EA3i \u0111\u01B0\u1EE3c n\u1ED9i dung: ",
                    contractLoadError),
                React.createElement("button", { className: secondary, onClick: () => selected.contractId && openContract({ id: selected.contractId, room_id: selected.id }) }, "Th\u1EED m\u1EDF l\u1EA1i")) : React.createElement("p", { className: "text-sm text-slate-600" }, "\u0110ang t\u1EA3i h\u1EE3p \u0111\u1ED3ng \u0111\u1EC3 ch\u1EE7 tr\u1ECD k\u00FD\u2026")),
            modal === 'contract' && contractDocument && !contractDocument.legacy && React.createElement("div", { className: "space-y-5 p-6" },
                React.createElement("div", { className: "text-center" },
                    React.createElement("p", { className: "text-xs font-semibold tracking-widest text-slate-500" }, "C\u1ED8NG H\u00D2A X\u00C3 H\u1ED8I CH\u1EE6 NGH\u0128A VI\u1EC6T NAM"),
                    React.createElement("p", { className: "text-sm" }, "\u0110\u1ED9c l\u1EADp \u2013 T\u1EF1 do \u2013 H\u1EA1nh ph\u00FAc"),
                    React.createElement("h2", { className: "mt-4 text-xl font-bold" }, contractDocument.document_json.title),
                    React.createElement("p", { className: "mt-1 text-sm text-slate-500" },
                        "M\u00E3 ",
                        contractDocument.contract_id,
                        " \u00B7 tr\u1EA1ng th\u00E1i ",
                        contractDocument.status)),
                React.createElement("div", { className: "grid gap-4 md:grid-cols-2" }, [['BÊN CHO THUÊ', contractDocument.document_json.landlord], ['BÊN THUÊ', contractDocument.document_json.tenant]].map(([title, party]) => React.createElement("section", { key: title, className: "rounded-xl border border-slate-200 p-4" },
                    React.createElement("h3", { className: "mb-3 font-semibold" }, title),
                    React.createElement("p", null,
                        party.name,
                        " \u00B7 ",
                        party.phone),
                    React.createElement("p", { className: "mt-1 text-sm text-slate-600" },
                        "Sinh ng\u00E0y ",
                        party.birth_date,
                        party.gender ? ` · Giới tính ${party.gender}` : '',
                        party.nationality ? ` · Quốc tịch ${party.nationality}` : '',
                        " \u00B7 CCCD ",
                        party.identity_number),
                    React.createElement("p", { className: "mt-1 text-sm text-slate-600" }, party.address),
                    party.identity_issue_date && React.createElement("p", { className: "mt-1 text-sm text-slate-600" },
                        "C\u1EA5p ng\u00E0y ",
                        party.identity_issue_date,
                        " t\u1EA1i ",
                        party.identity_issue_place)))),
                React.createElement("section", { className: "space-y-2 rounded-xl bg-slate-50 p-4" },
                    React.createElement("h3", { className: "font-semibold" }, "\u0110i\u1EC1u kho\u1EA3n thu\u00EA"),
                    React.createElement("p", null,
                        "\u0110\u1ECBa ch\u1EC9: ",
                        contractDocument.document_json.property.address,
                        ", ",
                        contractDocument.document_json.property.building,
                        ", ph\u00F2ng ",
                        contractDocument.document_json.property.room_id,
                        "."),
                    React.createElement("p", null,
                        "Th\u1EDDi h\u1EA1n: ",
                        contractDocument.document_json.terms.start_date,
                        " \u0111\u1EBFn ",
                        contractDocument.document_json.terms.end_date,
                        " (",
                        contractDocument.document_json.terms.term_months,
                        " th\u00E1ng)."),
                    React.createElement("p", null,
                        "Ti\u1EC1n thu\u00EA: ",
                        money(contractDocument.document_json.terms.rent_monthly),
                        "/th\u00E1ng \u00B7 \u0111\u1EB7t c\u1ECDc ",
                        money(contractDocument.document_json.terms.deposit),
                        " \u00B7 thanh to\u00E1n ",
                        contractDocument.document_json.terms.payment_method,
                        ", h\u1EA1n ng\u00E0y ",
                        contractDocument.document_json.terms.due_day,
                        "."),
                    React.createElement("p", null,
                        "\u0110i\u1EC7n: ",
                        money(contractDocument.document_json.terms.electric_rate),
                        "/kWh \u00B7 n\u01B0\u1EDBc: ",
                        money(contractDocument.document_json.terms.water_rate),
                        "/",
                        contractDocument.document_json.terms.water_unit,
                        " \u00B7 Wi-Fi ",
                        money(contractDocument.document_json.terms.internet_fee),
                        "/th\u00E1ng \u00B7 d\u1ECBch v\u1EE5 ",
                        money(contractDocument.document_json.terms.service_fee),
                        "/th\u00E1ng \u00B7 g\u1EEDi xe ",
                        money(contractDocument.document_json.terms.parking_fee),
                        "/th\u00E1ng."),
                    React.createElement("p", null,
                        "S\u1ED1 ng\u01B0\u1EDDi \u1EDF: ",
                        contractDocument.document_json.terms.occupants,
                        " \u00B7 k\u1EF3 l\u1EBB: ",
                        contractDocument.document_json.terms.rent_basis,
                        "."),
                    [['Trách nhiệm bên cho thuê', 'landlord'], ['Trách nhiệm bên thuê', 'tenant'], ['Thỏa thuận chung', 'common']].map(([title, key]) => React.createElement("div", { key: key },
                        React.createElement("h4", { className: "mt-3 font-medium" }, title),
                        React.createElement("ul", { className: "list-disc space-y-1 pl-5 text-sm" }, contractDocument.document_json.responsibilities[key].map((item) => React.createElement("li", { key: item }, item)))))),
                React.createElement("div", { className: "grid gap-4 md:grid-cols-2" }, [['Chữ ký bên cho thuê', 'landlord'], ['Chữ ký bên thuê', 'tenant']].map(([title, key]) => React.createElement("section", { key: key, className: "rounded-xl border border-slate-200 p-4" },
                    React.createElement("h3", { className: "font-semibold" }, title),
                    contractDocument[`${key}_signature`] ? React.createElement(React.Fragment, null,
                        React.createElement("img", { className: "mt-3 h-24 max-w-full border-b border-slate-300 object-contain", src: `data:image/png;base64,${contractDocument[`${key}_signature`]}`, alt: title }),
                        React.createElement("p", { className: "mt-2 text-xs text-slate-500" },
                            "\u0110\u00E3 k\u00FD l\u00FAc ",
                            contractDocument[`${key}_signed_at`])) : React.createElement("p", { className: "mt-2 text-sm text-slate-500" }, "Ch\u01B0a k\u00FD")))),
                contractDocument.status === 'Chờ chủ trọ ký' && React.createElement("section", { className: "space-y-3 rounded-xl border border-teal-200 bg-teal-50 p-4" },
                    React.createElement(SignaturePad, { label: "Ch\u1EEF k\u00FD b\u00EAn cho thu\u00EA (k\u00FD b\u1EB1ng chu\u1ED9t ho\u1EB7c m\u00E0n h\u00ECnh c\u1EA3m \u1EE9ng)", onChange: setLandlordSignature }),
                    React.createElement("label", { className: "flex gap-2 text-sm" },
                        React.createElement("input", { type: "checkbox", checked: landlordConsent, onChange: e => setLandlordConsent(e.target.checked) }),
                        "T\u00F4i \u0111\u00E3 \u0111\u1ECDc, \u0111\u1ED3ng \u00FD n\u1ED9i dung h\u1EE3p \u0111\u1ED3ng v\u00E0 x\u00E1c nh\u1EADn ch\u1EEF k\u00FD n\u00E0y l\u00E0 c\u1EE7a t\u00F4i."),
                    React.createElement("button", { className: primary, disabled: !landlordSignature || !landlordConsent, onClick: signContractAsLandlord }, "L\u01B0u ch\u1EEF k\u00FD b\u00EAn cho thu\u00EA")),
                contractDocument.status === 'Chờ khách ký' && React.createElement("section", { className: "space-y-3 rounded-lg bg-amber-50 p-4 text-sm text-amber-900" },
                    React.createElement("p", null, "Ch\u1EE7 tr\u1ECD \u0111\u00E3 k\u00FD. Sau khi \u0111\u1ED1i chi\u1EBFu \u1EA3nh CCCD v\u1EDBi b\u1EA3n g\u1ED1c v\u00E0 x\u00E1c nh\u1EADn \u0111\u00FAng ng\u01B0\u1EDDi, g\u1EEDi email m\u1EDDi kh\u00E1ch thu\u00EA m\u1EDF li\u00EAn k\u1EBFt b\u1EA3o m\u1EADt \u0111\u1EC3 \u0111\u1ECDc v\u00E0 k\u00FD. Li\u00EAn k\u1EBFt h\u1EBFt h\u1EA1n sau 7 ng\u00E0y, ch\u1EC9 d\u00F9ng m\u1ED9t l\u1EA7n."),
                    React.createElement("label", { className: "flex gap-2" },
                        React.createElement("input", { type: "checkbox", checked: identityConfirmed, onChange: e => setIdentityConfirmed(e.target.checked) }),
                        "T\u00F4i \u0111\u00E3 \u0111\u1ED1i chi\u1EBFu CCCD v\u1EDBi b\u1EA3n g\u1ED1c v\u00E0 x\u00E1c nh\u1EADn th\u00F4ng tin kh\u00E1ch thu\u00EA kh\u1EDBp."),
                    React.createElement("button", { className: primary, disabled: !identityConfirmed, onClick: async () => { try {
                            const result = await api('/api/admin/contract-invite', { contract: contractDocument.contract_id, identity_confirmed: identityConfirmed });
                            notify(`Đã gửi email mời ký tới ${result.email}.`);
                        }
                        catch (err) {
                            notify(err.message);
                        } } }, "G\u1EEDi email m\u1EDDi kh\u00E1ch k\u00FD")),
                contractDocument.status === 'Chờ chủ trọ xác nhận' && React.createElement("section", { className: "space-y-3 rounded-xl border border-amber-200 bg-amber-50 p-4" },
                    React.createElement("p", { className: "text-sm text-amber-900" }, "Kh\u00E1ch thu\u00EA \u0111\u00E3 k\u00FD. H\u00E3y ki\u1EC3m tra n\u1ED9i dung v\u00E0 ch\u1EEF k\u00FD, sau \u0111\u00F3 x\u00E1c nh\u1EADn \u0111\u1EC3 ho\u00E0n t\u1EA5t h\u1EE3p \u0111\u1ED3ng."),
                    React.createElement("button", { className: primary, onClick: async () => { try {
                            await api('/api/admin/contract-confirm', { contract: contractDocument.contract_id });
                            setContractDocument(await api(`/api/admin/contract-document?contract=${encodeURIComponent(contractDocument.contract_id)}`));
                            await refresh();
                            notify('Đã xác nhận hợp đồng và lưu trạng thái hoàn tất.');
                        }
                        catch (err) {
                            notify(err.message);
                        } } }, "Duy\u1EC7t v\u00E0 x\u00E1c nh\u1EADn h\u1EE3p \u0111\u1ED3ng")),
                React.createElement("div", { className: "flex gap-3" },
                    React.createElement("button", { className: secondary, onClick: () => window.print() },
                        React.createElement(Icon, { name: "download", size: 17 }),
                        "In / L\u01B0u PDF")),
                contractDocument.status === 'Đã ký' && React.createElement("section", { className: "space-y-3 rounded-xl border border-teal-200 bg-teal-50 p-4" },
                    React.createElement("h3", { className: "font-semibold" }, "L\u01B0u v\u00E0 g\u1EEDi b\u1EA3n PDF cu\u1ED1i c\u00F9ng"),
                    React.createElement("p", { className: "text-sm" }, "Ch\u1ECDn \u201CIn / L\u01B0u PDF\u201D, l\u01B0u file PDF, sau \u0111\u00F3 t\u1EA3i file \u0111\u00F3 l\u00EAn \u0111\u00E2y. H\u1EC7 th\u1ED1ng l\u01B0u SHA-256, kh\u00F3a kh\u00F4ng cho ghi \u0111\u00E8 phi\u00EAn b\u1EA3n v\u00E0 g\u1EEDi file qua email cho kh\u00E1ch c\u00F9ng \u0111\u1ECBa ch\u1EC9 email ch\u1EE7 tr\u1ECD khi SMTP \u0111\u00E3 c\u1EA5u h\u00ECnh."),
                    React.createElement("label", { className: "block text-sm" },
                        "PDF \u0111\u00E3 xu\u1EA5t t\u1EEB h\u1EE3p \u0111\u1ED3ng",
                        React.createElement("input", { type: "file", accept: "application/pdf,.pdf", className: `${input} mt-2 w-full`, onChange: async (e) => { const input = e.currentTarget; const file = input.files?.[0]; if (!file)
                                return; if (file.size > 12 * 1024 * 1024) {
                                notify('PDF phải nhỏ hơn 12 MB.');
                                input.value = '';
                                return;
                            } try {
                                const pdf = await new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.onerror = () => reject(new Error('Không đọc được PDF')); reader.readAsDataURL(file); });
                                const result = await api('/api/admin/contract-pdf', { contract: contractDocument.contract_id, pdf });
                                notify(result.email_error ? `Đã lưu PDF · SHA-256 ${result.sha256}. Email chưa gửi: ${result.email_error}` : `Đã lưu và gửi PDF · SHA-256 ${result.sha256}`);
                            }
                            catch (err) {
                                notify(err.message);
                            }
                            finally {
                                input.value = '';
                            } } })),
                    React.createElement("button", { className: secondary, onClick: async () => { try {
                            const r = await fetch(`/api/admin/contract-pdf?contract=${encodeURIComponent(contractDocument.contract_id)}`, { headers: { Authorization: `Bearer ${token}` } });
                            if (!r.ok) {
                                const x = await r.json();
                                throw Error(x.error || 'Không tải được PDF');
                            }
                            const url = URL.createObjectURL(await r.blob());
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = `hop-dong-${contractDocument.contract_id}.pdf`;
                            a.click();
                            URL.revokeObjectURL(url);
                        }
                        catch (err) {
                            notify(err.message);
                        } } }, "T\u1EA3i PDF \u0111\u00E3 l\u01B0u"))),
            modal === 'contract' && contractDocument?.legacy && React.createElement("form", { className: "space-y-4 p-6", onSubmit: async (e) => { e.preventDefault(); const agreement = Object.fromEntries(new FormData(e.currentTarget)); try {
                    await api('/api/admin/contract-document/create', { contract: contractDocument.id, agreement });
                    setContractDocument(await api(`/api/admin/contract-document?contract=${encodeURIComponent(contractDocument.id)}`));
                    await refresh();
                    notify('Đã tạo bản điện tử từ thông tin hợp đồng hiện có; cần chủ trọ và khách thuê ký trước khi bàn giao.');
                }
                catch (err) {
                    notify(err.message);
                } } },
                React.createElement(Badge, { tone: "amber" }, "Ch\u01B0a c\u00F3 h\u1ED3 s\u01A1 h\u1EE3p \u0111\u1ED3ng \u0111i\u1EC7n t\u1EED"),
                React.createElement("p", null,
                    "H\u1EE3p \u0111\u1ED3ng ",
                    contractDocument.id,
                    " \u00B7 ph\u00F2ng ",
                    contractDocument.room_id,
                    " \u00B7 ",
                    contractDocument.tenant),
                React.createElement("div", { className: "rounded-xl bg-slate-50 p-4 text-sm" },
                    React.createElement("p", null,
                        "Th\u1EDDi h\u1EA1n: ",
                        contractDocument.start_date || 'Chưa có dữ liệu',
                        " \u0111\u1EBFn ",
                        contractDocument.end_date || 'Chưa có dữ liệu'),
                    React.createElement("p", { className: "mt-2" },
                        "Ti\u1EC1n thu\u00EA: ",
                        money(Number(contractDocument.rent) || 0),
                        "/th\u00E1ng \u00B7 \u0111\u1EB7t c\u1ECDc: ",
                        money(Number(contractDocument.deposit) || 0)),
                    React.createElement("p", { className: "mt-2" },
                        "Tr\u1EA1ng th\u00E1i h\u1ED3 s\u01A1 hi\u1EC7n c\u00F3: ",
                        contractDocument.status || 'Chưa xác định')),
                React.createElement("p", { className: "rounded-lg bg-amber-50 p-3 text-sm text-amber-900" }, "Ch\u01B0a c\u00F3 n\u1ED9i dung ho\u1EB7c ch\u1EEF k\u00FD \u0111i\u1EC7n t\u1EED. B\u1ED5 sung c\u00E1c th\u00F4ng tin ph\u00E1p l\u00FD c\u00F2n thi\u1EBFu \u0111\u1EC3 t\u1EA1o b\u1EA3n \u0111i\u1EC7n t\u1EED; sau \u0111\u00F3 ch\u1EE7 tr\u1ECD v\u00E0 kh\u00E1ch thu\u00EA l\u1EA7n l\u01B0\u1EE3t k\u00FD. Ch\u01B0a th\u1EC3 b\u00E0n giao ph\u00F2ng tr\u01B0\u1EDBc khi k\u00FD \u0111\u1EE7."),
                React.createElement("h3", { className: "border-t pt-4 font-semibold" }, "Th\u00F4ng tin b\u00EAn cho thu\u00EA"),
                React.createElement("label", { className: "block text-sm" },
                    "H\u1ECD t\u00EAn",
                    React.createElement("input", { required: true, name: "landlord_name", className: `${input} mt-2 w-full` })),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", { className: "block text-sm" },
                        "Ng\u00E0y sinh",
                        React.createElement("input", { required: true, name: "landlord_birth_date", type: "date", defaultValue: landlordProfile.landlord_birth_date || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block text-sm" },
                        "\u0110i\u1EC7n tho\u1EA1i",
                        React.createElement("input", { required: true, name: "landlord_phone", type: "tel", inputMode: "numeric", pattern: "0[0-9]{9}", maxLength: 10, title: "Nh\u1EADp \u0111\u1EE7 10 ch\u1EEF s\u1ED1, b\u1EAFt \u0111\u1EA7u b\u1EB1ng 0.", placeholder: "0912345678", defaultValue: landlordProfile.landlord_phone || '', className: `${input} mt-2 w-full` }))),
                React.createElement("label", { className: "block text-sm" },
                    "\u0110\u1ECBa ch\u1EC9",
                    React.createElement("input", { required: true, name: "landlord_address", defaultValue: landlordProfile.landlord_address || '', className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block text-sm" },
                    "S\u1ED1 CCCD",
                    React.createElement("input", { required: true, name: "landlord_id_number", defaultValue: landlordProfile.landlord_id_number || '', className: `${input} mt-2 w-full` })),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", { className: "block text-sm" },
                        "Ng\u00E0y c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "landlord_id_issue_date", type: "date", defaultValue: landlordProfile.landlord_id_issue_date || '', className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block text-sm" },
                        "N\u01A1i c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "landlord_id_issue_place", defaultValue: landlordProfile.landlord_id_issue_place || '', className: `${input} mt-2 w-full` }))),
                React.createElement("h3", { className: "border-t pt-4 font-semibold" }, "Th\u00F4ng tin b\u1ED5 sung c\u1EE7a kh\u00E1ch thu\u00EA"),
                React.createElement("label", { className: "block text-sm" },
                    "\u0110\u1ECBa ch\u1EC9 th\u01B0\u1EDDng tr\u00FA",
                    React.createElement("input", { required: true, name: "tenant_address", className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block text-sm" },
                    "S\u1ED1 CCCD",
                    React.createElement("input", { required: true, name: "tenant_id_number", className: `${input} mt-2 w-full` })),
                React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" },
                    React.createElement("label", { className: "block text-sm" },
                        "Ng\u00E0y c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "tenant_id_issue_date", type: "date", className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block text-sm" },
                        "N\u01A1i c\u1EA5p CCCD",
                        React.createElement("input", { required: true, name: "tenant_id_issue_place", className: `${input} mt-2 w-full` }))),
                React.createElement("label", { className: "block text-sm" },
                    "\u0110\u1ECBa ch\u1EC9 nh\u00E0 tr\u1ECD",
                    React.createElement("input", { required: true, name: "rental_address", defaultValue: landlordProfile.rental_address || '', className: `${input} mt-2 w-full` })),
                React.createElement("label", { className: "block text-sm" },
                    "Ph\u01B0\u01A1ng th\u1EE9c thanh to\u00E1n",
                    React.createElement("select", { required: true, name: "payment_method", className: `${input} mt-2 w-full` },
                        React.createElement("option", { value: "" }, "Ch\u1ECDn ph\u01B0\u01A1ng th\u1EE9c"),
                        React.createElement("option", null, "Chuy\u1EC3n kho\u1EA3n"),
                        React.createElement("option", null, "Ti\u1EC1n m\u1EB7t"),
                        React.createElement("option", null, "Chuy\u1EC3n kho\u1EA3n ho\u1EB7c ti\u1EC1n m\u1EB7t"))),
                React.createElement("button", { className: `${primary} w-full` }, "T\u1EA1o b\u1EA3n \u0111i\u1EC7n t\u1EED v\u00E0 chuy\u1EC3n sang b\u01B0\u1EDBc k\u00FD")),
            modal === 'renew' && workflowContract && React.createElement("div", { className: "space-y-4 p-6" },
                workflowData.renewals.some((x) => String(x.contract_id) === String(workflowContract.id) && ['Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(x.status)) && React.createElement("p", { className: "rounded-lg bg-amber-50 p-3 text-sm text-amber-900" }, "\u0110ang c\u00F3 ph\u1EE5 l\u1EE5c gia h\u1EA1n c\u1EA7n ho\u00E0n t\u1EA5t ho\u1EB7c h\u1EE7y tr\u01B0\u1EDBc khi t\u1EA1o \u0111\u1EC1 ngh\u1ECB m\u1EDBi."),
                React.createElement("form", { className: "space-y-4", onSubmit: async (e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); try {
                        await api('/api/admin/renewals', { action: 'create', contract: workflowContract.id, new_end_date: fd.get('new_end_date'), rent: Number(fd.get('rent')), deposit: Number(fd.get('deposit')), due_day: Number(fd.get('due_day')), signature: renewalSignature, consent: renewalConsent });
                        await refresh();
                        setModal(null);
                        notify('Đã ký đề nghị gia hạn và gửi khách xác nhận');
                    }
                    catch (err) {
                        notify(err.message);
                    } } },
                    React.createElement("div", { className: "rounded-lg bg-teal-50 p-3 text-sm text-teal-900" },
                        "H\u1EE3p \u0111\u1ED3ng ",
                        workflowContract.id,
                        " \u00B7 kh\u00E1ch ",
                        workflowContract.tenant,
                        " \u00B7 h\u1EBFt h\u1EA1n ",
                        workflowContract.end_date,
                        ". H\u1EC7 th\u1ED1ng gi\u1EEF b\u1EA3n h\u1EE3p \u0111\u1ED3ng c\u0169 v\u00E0 ch\u1EC9 c\u1EADp nh\u1EADt \u0111i\u1EC1u kho\u1EA3n sau khi kh\u00E1ch k\u00FD, ch\u1EE7 tr\u1ECD x\u00E1c nh\u1EADn."),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y k\u1EBFt th\u00FAc m\u1EDBi",
                        React.createElement("input", { required: true, name: "new_end_date", type: "date", min: workflowContract.end_date || todayLocal, className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ti\u1EC1n thu\u00EA m\u1EDBi / th\u00E1ng",
                        React.createElement("input", { required: true, name: "rent", type: "number", min: "0", defaultValue: workflowContract.rent || 0, className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ti\u1EC1n c\u1ECDc",
                        React.createElement("input", { required: true, name: "deposit", type: "number", min: "0", defaultValue: workflowContract.deposit || 0, className: `${input} mt-2 w-full` })),
                    React.createElement("label", { className: "block" },
                        "Ng\u00E0y thanh to\u00E1n h\u00E0ng th\u00E1ng",
                        React.createElement("input", { required: true, name: "due_day", type: "number", min: "1", max: "28", defaultValue: workflowContract.due_day || 5, className: `${input} mt-2 w-full` })),
                    React.createElement(SignaturePad, { label: "Ch\u1EEF k\u00FD ch\u1EE7 tr\u1ECD cho ph\u1EE5 l\u1EE5c gia h\u1EA1n", onChange: setRenewalSignature }),
                    React.createElement("label", { className: "flex gap-2 text-sm" },
                        React.createElement("input", { type: "checkbox", checked: renewalConsent, onChange: e => setRenewalConsent(e.target.checked) }),
                        "T\u00F4i \u0111\u00E3 \u0111\u1ECDc v\u00E0 \u0111\u1ED3ng \u00FD v\u1EDBi c\u00E1c \u0111i\u1EC1u kho\u1EA3n gia h\u1EA1n n\u00EAu tr\u00EAn."),
                    workflowData.renewals.filter((x) => String(x.contract_id) === String(workflowContract.id)).map((x) => React.createElement("div", { key: x.id, className: "space-y-3 rounded-lg border border-slate-200 p-3 text-sm" },
                        React.createElement("p", { className: "font-semibold" },
                            x.id,
                            " \u00B7 ",
                            x.status),
                        React.createElement("p", { className: "text-slate-600" },
                            "Th\u1EDDi h\u1EA1n ",
                            x.old_end_date,
                            " \u2192 ",
                            x.new_end_date,
                            " \u00B7 thu\u00EA ",
                            money(Number(x.rent)),
                            "/th\u00E1ng \u00B7 c\u1ECDc ",
                            money(Number(x.deposit)),
                            " \u00B7 h\u1EA1n ng\u00E0y ",
                            x.due_day),
                        React.createElement("div", { className: "grid gap-3 sm:grid-cols-2" }, [['Chủ trọ', 'landlord_signature', 'landlord_signed_at'], ['Khách thuê', 'tenant_signature', 'tenant_signed_at']].map(([label, sig, time]) => React.createElement("div", { key: label, className: "rounded-lg bg-slate-50 p-2" },
                            React.createElement("span", { className: "text-xs font-semibold" }, label),
                            x[sig] ? React.createElement(React.Fragment, null,
                                React.createElement("img", { className: "mt-1 h-16 max-w-full object-contain", src: `data:image/png;base64,${x[sig]}`, alt: `Chữ ký ${label}` }),
                                React.createElement("small", null, x[time])) : React.createElement("p", { className: "mt-2 text-xs text-slate-500" }, "Ch\u01B0a k\u00FD")))),
                        x.status === 'Chờ chủ trọ xác nhận' && React.createElement("button", { type: "button", className: "min-h-10 rounded-lg bg-amber-600 px-3 text-xs font-semibold text-white", onClick: async () => { if (!window.confirm('Xác nhận đã kiểm tra phụ lục và chữ ký khách thuê?'))
                                return; try {
                                await api('/api/admin/renewals', { action: 'confirm', renewal_id: x.id });
                                await refresh();
                                notify('Đã xác nhận gia hạn và cập nhật thời hạn hợp đồng');
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "X\u00E1c nh\u1EADn ph\u1EE5 l\u1EE5c"),
                        ['Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(x.status) && React.createElement("button", { type: "button", className: "ml-3 text-red-700 underline", onClick: async () => { if (!window.confirm('Hủy đề nghị gia hạn này?'))
                                return; try {
                                await api('/api/admin/renewals', { action: 'cancel', renewal_id: x.id });
                                await refresh();
                                notify('Đã hủy đề nghị gia hạn');
                            }
                            catch (err) {
                                notify(err.message);
                            } } }, "H\u1EE7y \u0111\u1EC1 ngh\u1ECB"))),
                    React.createElement("button", { disabled: !renewalSignature || !renewalConsent || workflowData.renewals.some((x) => String(x.contract_id) === String(workflowContract.id) && ['Chờ khách ký', 'Chờ chủ trọ xác nhận'].includes(x.status)), className: `${primary} w-full` }, "K\u00FD v\u00E0 g\u1EEDi \u0111\u1EC1 ngh\u1ECB gia h\u1EA1n"))),
            modal === 'terminate' && React.createElement("div", { className: "space-y-5 p-6" },
                React.createElement("p", null, "H\u00E3y d\u00F9ng quy tr\u00ECnh b\u00E1o tr\u1EA3 ph\u00F2ng, ki\u1EC3m tra t\u00E0i s\u1EA3n v\u00E0 thanh l\u00FD \u1EDF m\u1EE5c H\u1EE3p \u0111\u1ED3ng."),
                React.createElement("button", { className: secondary, onClick: () => setModal(null) }, "\u0110\u00F3ng")),
            modal === 'notifications' && React.createElement("div", { className: "space-y-4 p-6" },
                React.createElement("p", null,
                    "C\u00F3 ",
                    (overview.invoices || []).filter((i) => i.status !== 'Đã thanh toán').length,
                    " h\u00F3a \u0111\u01A1n ch\u01B0a thanh to\u00E1n."),
                React.createElement("button", { className: "min-h-11 text-left", onClick: () => { setModal(null); navigate('invoices'); } },
                    "Xem h\u00F3a \u0111\u01A1n ",
                    React.createElement("span", { className: "text-teal-700" }, "\u2192"))),
            modal === 'profile' && React.createElement("div", { className: "space-y-3 p-6" },
                React.createElement("h3", { className: "text-lg font-semibold" }, user.name),
                React.createElement("p", null, "Ch\u1EE7 nh\u00E0 tr\u1ECD"),
                React.createElement("p", { className: "text-slate-500" },
                    rooms.length,
                    " ph\u00F2ng \u00B7 ",
                    overview.buildings?.map((b) => b.building).join(', ') || 'Chưa có dãy'),
                React.createElement("button", { className: secondary, onClick: () => { localStorage.removeItem('tronha-admin-token'); setToken(''); setUser(null); } }, "\u0110\u0103ng xu\u1EA5t")),
            modal === 'help' && React.createElement("div", { className: "space-y-4 p-6" },
                React.createElement("p", null, "Th\u00F4ng tin qu\u1EA3n l\u00FD v\u00E0 h\u1ED3 s\u01A1 nh\u00E0 tr\u1ECD."))));
}
export default App;
