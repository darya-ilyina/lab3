const state = { dishes: [], cart: new Map(), user: null, filter: 'all' };
const $ = (id) => document.getElementById(id);
const money = (value) => `${Number(value).toFixed(2)} BYN`;
const headers = (json = false) => ({ ...(json ? {'Content-Type':'application/json'} : {}), ...(state.user ? {'X-User-Id':state.user.id} : {}) });
const emojiFor = (name) => /суп|лапш|рамен/i.test(name) ? '🍜' : /салат/i.test(name) ? '🥗' : /пицц/i.test(name) ? '🍕' : /бургер/i.test(name) ? '🍔' : /картоф|фри/i.test(name) ? '🍟' : /напит|сок|лимонад/i.test(name) ? '🥤' : /десерт|торт|чизкейк/i.test(name) ? '🍰' : '🍽️';
async function api(url, options = {}) {
  const response = await fetch(url, { ...options, headers: { ...headers(!!options.body), ...(options.headers || {}) } });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error?.message || result.detail?.message || result.detail || 'Ошибка запроса');
  return result.data ?? result;
}
function toast(text) { $('toast').textContent = text; $('toast').classList.add('show'); setTimeout(() => $('toast').classList.remove('show'), 2600); }
function openDrawer(html) { $('drawerContent').innerHTML = html; $('overlay').classList.add('open'); }
function closeDrawer() { $('overlay').classList.remove('open'); }
$('closeDrawer').addEventListener('click', closeDrawer);
$('overlay').addEventListener('click', e => { if (e.target === $('overlay')) closeDrawer(); });

async function loadDishes() {
  try { state.dishes = await api('/api/v1/dishes'); renderDishes(); }
  catch (e) { $('dishGrid').innerHTML = `<div class="empty-state">Не удалось загрузить меню: ${e.message}</div>`; }
}
function renderDishes() {
  const visible = state.dishes.filter(d => state.filter === 'all' || (state.filter === 'main' ? !/напит|десерт|закуск/i.test(d.name) : state.filter === 'snack' ? /закуск|картоф|наггет/i.test(d.name) : /напит|сок|лимонад/i.test(d.name)));
  $('dishGrid').innerHTML = visible.length ? visible.map(d => `<article class="dish-card"><div class="dish-visual">${emojiFor(d.name)}</div><div class="dish-info"><h3>${escapeHtml(d.name)}</h3><p>${escapeHtml(d.description || 'Приготовлено с заботой и свежими ингредиентами.')}</p><div class="dish-bottom"><span class="price">${money(d.price)}</span><button class="add-btn" data-add="${d.id}" aria-label="Добавить в корзину">+</button></div></div></article>`).join('') : '<div class="empty-state">В этой категории пока нет блюд.</div>';
  document.querySelectorAll('[data-add]').forEach(btn => btn.addEventListener('click', () => addToCart(btn.dataset.add)));
}
function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function addToCart(id) { state.cart.set(id, (state.cart.get(id) || 0) + 1); updateCartCount(); toast('Добавлено в корзину'); }
function updateCartCount() { $('cartCount').textContent = [...state.cart.values()].reduce((a,b) => a+b, 0); }
function cartHtml() {
  const lines = [...state.cart.entries()].map(([id, qty]) => ({dish:state.dishes.find(d => d.id === id), qty})).filter(x => x.dish);
  const total = lines.reduce((sum, x) => sum + Number(x.dish.price) * x.qty, 0);
  return `<span class="eyebrow">ВАШ ВЫБОР</span><h2>Корзина</h2>${lines.length ? lines.map(x => `<div class="cart-line"><div><b>${escapeHtml(x.dish.name)}</b><div class="muted">${money(x.dish.price)} · ${money(Number(x.dish.price)*x.qty)}</div></div><div class="qty"><button data-minus="${x.dish.id}">−</button><b>${x.qty}</b><button data-plus="${x.dish.id}">+</button></div></div>`).join('') : '<p class="muted">Корзина пока пуста. Самое время выбрать что-нибудь вкусное!</p>'}<div class="total"><span>Итого</span><span>${money(total)}</span></div>${lines.length ? `<button class="btn primary" id="checkoutBtn">Перейти к оформлению →</button>` : ''}`;
}
function showCart() {
  openDrawer(cartHtml());
  document.querySelectorAll('[data-minus]').forEach(b => b.onclick = () => { const id=b.dataset.minus, n=(state.cart.get(id)||0)-1; if(n<=0)state.cart.delete(id);else state.cart.set(id,n);showCart();updateCartCount(); });
  document.querySelectorAll('[data-plus]').forEach(b => b.onclick = () => { const id=b.dataset.plus;state.cart.set(id,(state.cart.get(id)||0)+1);showCart();updateCartCount(); });
  $('checkoutBtn')?.addEventListener('click', showCheckout);
}
function showCheckout() {
  if (!state.user) { showAuth('login', 'Чтобы оформить заказ, войдите в аккаунт.'); return; }
  const total=[...state.cart].reduce((s,[id,q])=>s+Number(state.dishes.find(d=>d.id===id)?.price||0)*q,0);
  openDrawer(`<span class="eyebrow">ПОСЛЕДНИЙ ШАГ</span><h2>Оформление заказа</h2><form id="checkoutForm"><label>Адрес доставки</label><textarea name="address" required minlength="3" placeholder="Улица, дом, квартира"></textarea><div class="total"><span>К оплате</span><span>${money(total)}</span></div><button class="btn primary">Подтвердить заказ →</button></form>`);
  $('checkoutForm').onsubmit=async e=>{e.preventDefault();const items=[...state.cart].map(([dishId,quantity])=>({dishId,quantity}));try{const result=await api('/api/v1/orders',{method:'POST',body:JSON.stringify({deliveryAddress:new FormData(e.target).get('address'),items})});state.cart.clear();updateCartCount();closeDrawer();toast(`Заказ создан: ${result.id.slice(0,8)}`);loadOrders();}catch(err){toast(err.message);}};
}
function showAuth(mode='login', note='') {
  const login = mode==='login';
  openDrawer(`<span class="eyebrow">FOODGO · ЛИЧНЫЙ КАБИНЕТ</span><h2>${login?'С возвращением!':'Создать аккаунт'}</h2>${note?`<p class="muted">${escapeHtml(note)}</p>`:''}<form id="authForm">${login?'':`<label>Ваше имя</label><input name="fullName" required minlength="2" placeholder="Имя Фамилия">`}<label>Email</label><input name="email" type="email" required placeholder="name@example.com"><label>Пароль</label><input name="password" type="password" required minlength="8" placeholder="Не менее 8 символов"><button class="btn primary">${login?'Войти в аккаунт':'Зарегистрироваться'}</button></form><button class="switch" id="switchAuth">${login?'Нет аккаунта? Зарегистрироваться':'Уже есть аккаунт? Войти'}</button><button class="switch" id="confirmEmail">Подтвердить email</button><button class="switch" id="resetPassword">Восстановить пароль</button><p class="muted" id="authMessage"></p>`);
  $('switchAuth').onclick=()=>showAuth(login?'register':'login');
  $('confirmEmail').onclick=showConfirmEmail;
  $('resetPassword').onclick=showReset;
  $('authForm').onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));try{if(login){const user=await api('/api/v1/auth/login',{method:'POST',body:JSON.stringify(d)});state.user=user;localStorage.setItem('foodgoUserId',user.id);toast(`Добро пожаловать, ${user.fullName}!`);closeDrawer();$('accountBtn').textContent='✓';loadOrders();}else{await api('/api/v1/auth/register',{method:'POST',body:JSON.stringify(d)});$('authMessage').textContent='Регистрация успешна. Теперь подтвердите email и войдите.';}}catch(err){$('authMessage').textContent=err.message;}};
}
function showConfirmEmail(){openDrawer(`<span class="eyebrow">ЕЩЁ НЕМНОГО</span><h2>Подтверждение email</h2><p class="muted">Введите адрес, указанный при регистрации. После подтверждения можно войти.</p><form id="confirmForm"><label>Email</label><input name="email" type="email" required><button class="btn primary">Подтвердить email</button></form><p id="confirmMessage" class="muted"></p>`);$('confirmForm').onsubmit=async e=>{e.preventDefault();try{await api('/api/v1/auth/confirm-email',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});$('confirmMessage').textContent='Email подтверждён. Теперь можно войти.';}catch(err){$('confirmMessage').textContent=err.message;}};}
function showReset(){openDrawer(`<span class="eyebrow">ВОССТАНОВЛЕНИЕ ДОСТУПА</span><h2>Новый пароль</h2><form id="resetForm"><label>Email</label><input name="email" type="email" required><label>Новый пароль</label><input name="newPassword" type="password" minlength="8" required><button class="btn primary">Изменить пароль</button></form><p id="resetMessage" class="muted"></p>`);$('resetForm').onsubmit=async e=>{e.preventDefault();try{await api('/api/v1/auth/password-reset',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});$('resetMessage').textContent='Пароль изменён. Теперь войдите.';}catch(err){$('resetMessage').textContent=err.message;}};}
async function loadOrders(){if(!state.user)return;$('ordersList').innerHTML='<p class="muted">Загружаем заказы…</p>';try{const rows=await api('/api/v1/orders');$('ordersList').innerHTML=rows.length?rows.map(o=>`<div class="order-row"><div><b>Заказ ${o.id.slice(0,8)}</b><div class="muted">${new Date(o.createdAt).toLocaleString('ru-RU')} · ${money(o.totalPrice)}</div></div><span class="status">${statusTitle(o.status)}</span></div>`).join(''):'<p class="muted">Заказов пока нет. Выберите что-нибудь в меню!</p>';}catch(e){$('ordersList').innerHTML=`<p class="muted">${e.message}</p>`;}}
function statusTitle(s){return ({NEW:'Новый',COOKING:'Готовится',DELIVERING:'В доставке',DELIVERED:'Доставлен',CANCELLED:'Отменён'})[s]||s;}
$('cartBtn').onclick=showCart;$('accountBtn').onclick=()=>{if(!state.user){showAuth();return;}openDrawer(`<span class="eyebrow">ВАШ ПРОФИЛЬ</span><h2>${escapeHtml(state.user.fullName)}</h2><p>${escapeHtml(state.user.email)}</p><p class="muted">Роль: ${state.user.role}</p>${['OPERATOR','ADMIN'].includes(state.user.role)?'<button class="btn light" id="staffPanelBtn">Панель сотрудника</button>':''}<button class="btn primary" id="logoutBtn">Выйти из аккаунта</button>`);$('logoutBtn').onclick=logout;if($('staffPanelBtn'))$('staffPanelBtn').onclick=showStaffPanel;};
async function logout(){try{await api('/api/v1/auth/logout',{method:'POST'});}catch{}state.user=null;localStorage.removeItem('foodgoUserId');$('accountBtn').textContent='♙';closeDrawer();toast('Вы вышли из аккаунта');$('ordersList').innerHTML='<p class="muted">Войдите в аккаунт, чтобы увидеть свои заказы.</p>';}
async function showStaffPanel(){try{const orders=await api('/api/v1/orders');let extra='';if(state.user.role==='ADMIN'){const operators=await api('/api/v1/operators');extra=`<h3>Операторы</h3>${operators.map(x=>`<div class="cart-line"><span>${escapeHtml(x.fullName)} · ${escapeHtml(x.email)}</span><b>${x.isBlocked?'Заблокирован':'Активен'}</b></div>`).join('')}<h3>Добавить блюдо</h3><form id="dishCreateForm"><label>Название</label><input name="name" required><label>Описание</label><textarea name="description"></textarea><label>Цена (BYN)</label><input name="price" type="number" min="0.01" step="0.01" required><button class="btn primary">Создать блюдо</button></form>`;}openDrawer(`<span class="eyebrow">РАБОЧЕЕ ПРОСТРАНСТВО</span><h2>${state.user.role==='ADMIN'?'Панель администратора':'Панель оператора'}</h2><h3>Заказы</h3>${orders.map(o=>`<div class="cart-line"><div><b>${o.id.slice(0,8)}</b><div class="muted">${statusTitle(o.status)} · ${money(o.totalPrice)}</div></div>${['NEW','COOKING','DELIVERING'].includes(o.status)?`<button class="btn light" data-next="${o.id}">Далее →</button>`:''}</div>`).join('')}${extra}`);document.querySelectorAll('[data-next]').forEach(b=>b.onclick=async()=>{const order=orders.find(o=>o.id===b.dataset.next);const next={NEW:'COOKING',COOKING:'DELIVERING',DELIVERING:'DELIVERED'}[order.status];try{await api(`/api/v1/orders/${order.id}/status`,{method:'PATCH',body:JSON.stringify({status:next})});toast('Статус заказа обновлён');showStaffPanel();loadOrders();}catch(e){toast(e.message);}});$('dishCreateForm')?.addEventListener('submit',async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));d.price=Number(d.price);try{await api('/api/v1/dishes',{method:'POST',body:JSON.stringify(d)});toast('Блюдо добавлено');await loadDishes();showStaffPanel();}catch(err){toast(err.message);}});}catch(e){toast(e.message);}}
$('refreshOrders').onclick=loadOrders;
document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-filter]').forEach(x=>x.classList.toggle('active',x===b));state.filter=b.dataset.filter;renderDishes();});
(async()=>{const saved=localStorage.getItem('foodgoUserId');if(saved){try{const user=await fetch('/api/v1/account',{headers:{'X-User-Id':saved}}).then(r=>r.json());if(user.data){state.user=user.data;$('accountBtn').textContent='✓';}}catch{localStorage.removeItem('foodgoUserId');}}await loadDishes();loadOrders();})();
