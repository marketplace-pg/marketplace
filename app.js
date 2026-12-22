let token=localStorage.getItem('boxion_token'), me=null;

const api=async(path,opts={})=>{
  opts.headers={...(opts.headers||{}),...(token?{Authorization:'Bearer '+token}:{})};
  if(opts.body&&typeof opts.body!=='string'){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(opts.body)}
  const r=await fetch('/api'+path,opts);
  const d=await r.json().catch(()=>({detail:'Unexpected server response'}));
  if(!r.ok)throw Error(d.detail||'Request failed');
  return d;
};

function toast(s){
  const t=document.getElementById('toast'); t.textContent=s; t.style.display='block';
  setTimeout(()=>t.style.display='none',3500);
}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}

async function load(){
  try{
    const [ls,ss]=await Promise.all([api('/listings'),api('/sectors')]);
    document.getElementById('listingCount').textContent=ls.length;
    renderListings(ls); renderSectors(ss);
    if(token){
      me=await api('/me');
      document.getElementById('auth').innerHTML=`<span class="muted">${esc(me.full_name)} · ${esc(me.role)}</span> ${me.role==='buyer'?'<button class="outline" onclick="openCart()">Cart</button>':''} <button class="outline" onclick="openNotifications()">Notifications</button> <button class="outline" onclick="openSecurity()">Security</button> <button class="outline" onclick="openDashboard()">Dashboard</button> <button class="outline" onclick="logout()">Sign out</button>`;
    }
  }catch(e){toast(e.message)}
}

function renderListings(ls){
  const el=document.getElementById('listings');
  if(!ls.length){el.innerHTML='<div class="empty">No active listings yet. Approved seller listings will appear here.</div>';return}
  el.innerHTML=ls.map(x=>`
    <article class="listing">
      <span class="pill">${esc(x.listing_type)}</span>
      <h3>${esc(x.title)}</h3>
      <p>${esc((x.description||'').slice(0,145))}</p>
      <div class="price">${x.price==null?'Request a quote':esc(x.currency)+' '+Number(x.price).toLocaleString()}</div>
      <div class="meta">${esc(x.business_name||x.full_name)} · ${esc(x.location||'Papua New Guinea')}</div>
      <button style="margin-top:14px;padding:9px 12px;font-size:11px" onclick="contactSeller(${x.seller_id||0},${x.id})">Enquire / quote</button>
      ${me?.role==='buyer'?`<button class="outline" style="margin:14px 0 0 6px;padding:8px 10px;font-size:11px" onclick="placeOrder(${x.id},${x.price==null?'null':x.price})">Order</button>`:''}
      ${me?.role==='buyer'&&x.price!=null?`<button class="outline" style="margin:14px 0 0 6px;padding:8px 10px;font-size:11px" onclick="addToCart(${x.id})">Add to cart</button>`:''}
    </article>`).join('');
}

function renderSectors(ss){
  document.getElementById('sectors').innerHTML=ss.map(s=>`<div class="sector"><b>${esc(s.code)}</b><span>${esc(s.name)}</span></div>`).join('');
}

async function search(){
  try{
    const q=document.getElementById('q').value,type=document.getElementById('type').value;
    const params=new URLSearchParams();
    if(q)params.set('q',q); if(type)params.set('listing_type',type);
    renderListings(await api('/listings?'+params));
  }catch(e){toast(e.message)}
}

function showModal(html){document.getElementById('authContent').innerHTML=html;document.getElementById('modal').classList.add('show')}
function hideAuth(){document.getElementById('modal').classList.remove('show')}

function showAuth(role='buyer'){
  showModal(`<h2>Join BOXION</h2><p class="muted">Create a buyer or seller account.</p>
    <div class="field"><span>Account type</span><select id="role" onchange="sellerFields()"><option value="buyer" ${role==='buyer'?'selected':''}>Buyer</option><option value="seller" ${role==='seller'?'selected':''}>Seller</option></select></div>
    <div class="field"><span>Full name</span><input id="name"></div>
    <div class="field"><span>Email</span><input id="email" type="email"></div>
    <div class="field"><span>Password (minimum 10 characters)</span><input id="password" type="password"></div>
    <div class="field"><span>Phone</span><input id="phone" placeholder="+675"></div><div id="sellerFields"></div>
    <button class="wide" onclick="register()">Create account</button><p class="muted">Already registered? <a href="#" onclick="loginForm();return false">Sign in</a></p>`);
  sellerFields();
}

function sellerFields(){
  const host=document.getElementById('sellerFields'); if(!host)return;
  const seller=document.getElementById('role')?.value==='seller';
  host.innerHTML=seller?`<div class="field"><span>Business name</span><input id="business"></div><div class="field"><span>Province</span><select id="province">${['National Capital District','Central','Gulf','Western','Milne Bay','Oro','Southern Highlands','Hela','Enga','Western Highlands','Jiwaka','Chimbu (Simbu)','Eastern Highlands','Morobe','Madang','East Sepik','West Sepik (Sandaun)','East New Britain','West New Britain','New Ireland','Manus','Autonomous Region of Bougainville'].map(x=>`<option>${esc(x)}</option>`).join('')}</select></div><div class="field"><span>Town / location</span><input id="town"></div>`:'';
}

async function register(){
  try{
    const role=document.getElementById('role').value,p={role,full_name:document.getElementById('name').value,email:document.getElementById('email').value,password:document.getElementById('password').value,phone:document.getElementById('phone').value};
    if(role==='seller'){p.business_name=document.getElementById('business').value;p.province=document.getElementById('province').value;p.town=document.getElementById('town').value}
    const d=await api('/auth/register',{method:'POST',body:p});
    token=d.access_token;localStorage.setItem('boxion_token',token);hideAuth();toast('Account created.');load();
  }catch(e){toast(e.message)}
}

function loginForm(){
  showModal(`<h2>Sign in</h2><div class="field"><span>Email</span><input id="email" type="email"></div><div class="field"><span>Password</span><input id="password" type="password"></div><button class="wide" onclick="login()">Sign in</button><p class="muted"><a href="#" onclick="showAuth();return false">Create an account</a></p>`);
}

async function login(){
  try{const d=await api('/auth/login',{method:'POST',body:{email:document.getElementById('email').value,password:document.getElementById('password').value}});token=d.access_token;localStorage.setItem('boxion_token',token);hideAuth();toast('Signed in.');load()}catch(e){toast(e.message)}
}
function logout(){token=null;localStorage.removeItem('boxion_token');me=null;document.getElementById('auth').innerHTML='<button class="outline" onclick="showAuth()">Sign in / Register</button>';toast('Signed out');load()}

function contactSeller(recipientId,listingId){
  if(!token){showAuth();toast('Sign in to contact sellers.');return}
  showModal(`<h2>Send an enquiry</h2><div class="field"><span>Message</span><textarea id="messageBody" rows="5" placeholder="Describe your requirement"></textarea></div><button class="wide" onclick="sendMessage(${recipientId},${listingId})">Send message</button>
    <button class="outline wide" style="margin-top:8px" onclick="openRfq(${listingId})">Create RFQ instead</button>`);
}
async function sendMessage(recipientId,listingId){
  try{await api('/messages',{method:'POST',body:{recipient_id:recipientId,listing_id:listingId,body:document.getElementById('messageBody').value}});hideAuth();toast('Message sent')}catch(e){toast(e.message)}
}
function openRfq(listingId){
  showModal(`<h2>Request a quotation</h2><div class="field"><span>Requirement title</span><input id="rfqTitle"></div><div class="field"><span>Details</span><textarea id="rfqDetails" rows="5"></textarea></div><div class="field"><span>Quantity</span><input id="rfqQty" type="number" min="0"></div><button class="wide" onclick="sendRfq(${listingId})">Submit RFQ</button>`);
}
async function sendRfq(listingId){
  try{const d=await api('/rfqs',{method:'POST',body:{listing_id:listingId,title:document.getElementById('rfqTitle').value,details:document.getElementById('rfqDetails').value,quantity:Number(document.getElementById('rfqQty').value)||null}});hideAuth();toast('RFQ submitted (#'+d.id+')')}catch(e){toast(e.message)}
}

async function placeOrder(listingId,price){
  if(!token){showAuth('buyer');return}
  if(price===null){openRfq(listingId);return}
  showModal(`<h2>Place demo order</h2><div class="field"><span>Quantity</span><input id="orderQty" type="number" min="0.01" value="1"></div><p class="muted">This creates an order record only. No payment is collected.</p><button class="wide" onclick="submitOrder(${listingId})">Place order</button>`);
}
async function submitOrder(listingId){
  try{const d=await api('/orders',{method:'POST',body:{listing_id:listingId,quantity:Number(document.getElementById('orderQty').value)}});hideAuth();toast('Order #'+d.id+' recorded · '+d.currency+' '+Number(d.total).toLocaleString())}catch(e){toast(e.message)}
}

async function addToCart(listingId){
  if(!token){showAuth('buyer');return}
  showModal(`<h2>Add to cart</h2><div class="field"><span>Quantity</span><input id="cartQty" type="number" min="0.01" value="1"></div><button class="wide" onclick="submitCartItem(${listingId})">Add to cart</button>`);
}
async function submitCartItem(listingId){
  try{await api('/cart/items',{method:'POST',body:{listing_id:listingId,quantity:Number(document.getElementById('cartQty').value)}});hideAuth();toast('Added to cart')}catch(e){toast(e.message)}
}
async function openCart(){
  try{
    const cart=await api('/cart');
    showModal(`<h2>Your cart</h2>${cart.items.length?cart.items.map(i=>`<p>${esc(i.title)} · ${Number(i.quantity)} × ${esc(i.currency)} ${Number(i.unit_price).toLocaleString()} <button class="outline" style="padding:5px 8px" onclick="removeCartItem(${i.listing_id})">Remove</button></p>`).join(''):'<p class="muted">Your cart is empty.</p>'}<h3>Total: ${esc(cart.currency)} ${Number(cart.total).toLocaleString()}</h3>${cart.items.length?'<button class="wide" onclick="checkoutCart()">Checkout demo order</button>':''}`);
  }catch(e){toast(e.message)}
}
async function removeCartItem(listingId){try{await api('/cart/items/'+listingId,{method:'DELETE'});openCart()}catch(e){toast(e.message)}}
async function checkoutCart(){try{const d=await api('/cart/checkout',{method:'POST'});hideAuth();toast(d.orders.length+' demo orders recorded. No payment collected.')}catch(e){toast(e.message)}}
async function openSecurity(){
  showModal(`<h2>Account security</h2><div class="field"><span>Current password</span><input id="currentPassword" type="password"></div><div class="field"><span>New password (minimum 10 characters)</span><input id="newPassword" type="password"></div><button class="wide" onclick="changePassword()">Change password</button>`);
}
async function changePassword(){
  try{await api('/me/password',{method:'POST',body:{current_password:document.getElementById('currentPassword').value,new_password:document.getElementById('newPassword').value}});hideAuth();toast('Password changed')}catch(e){toast(e.message)}
}

async function openNotifications(){
  try{
    const notifications=await api('/notifications');
    showModal(`<h2>Notifications</h2>${notifications.length?notifications.map(n=>`<p><b>${esc(n.title)}</b><br><span class="muted">${esc(n.body)}</span></p>`).join(''):'<p class="muted">No notifications yet.</p>'}`);
  }catch(e){toast(e.message)}
}

async function openDashboard(){
  if(!token){showAuth();return}
  try{
    if(me?.role==='seller') return openSellerDashboard();
    if(me?.role==='admin') return openAdminDashboard();
    const [orders,messages,rfqs,quotes]=await Promise.all([api('/orders'),api('/messages'),api('/rfqs'),api('/quotes')]);
    showModal(`<h2>Buyer dashboard</h2><h3>Orders</h3>${orders.length?orders.map(o=>`<p>#${o.id} · ${esc(o.status)} · PGK ${Number(o.total).toLocaleString()}</p>`).join(''):'<p class="muted">No orders yet.</p>'}<h3>RFQs</h3>${rfqs.length?rfqs.map(r=>`<p>#${r.id} · ${esc(r.title)} · ${esc(r.status)}</p>`).join(''):'<p class="muted">No RFQs yet.</p>'}<h3>Quotes</h3>${quotes.length?quotes.map(q=>`<p>#${q.id} · ${esc(q.seller_name)} · PGK ${Number(q.price).toLocaleString()} · ${esc(q.status)} ${q.status==='sent'?`<button class="outline" style="padding:5px 8px" onclick="acceptQuote(${q.id})">Accept</button>`:''}</p>`).join(''):'<p class="muted">No quotes yet.</p>'}<h3>Messages</h3>${messages.length?messages.map(m=>`<p>${esc(m.sender_name)}: ${esc(m.body)}</p>`).join(''):'<p class="muted">No messages yet.</p>'}`);
  }catch(e){toast(e.message)}
}

async function openSellerDashboard(){
  try{
    const [listings,rfqs,orders,messages]=await Promise.all([api('/me/listings'),api('/rfqs'),api('/orders'),api('/messages')]);
    showModal(`<h2>Seller dashboard</h2>
      <button class="wide" onclick="openListingForm()">Create listing</button>
      <button class="outline wide" style="margin-top:8px" onclick="openBusinessProfile()">Manage business profile</button>
      <h3>My listings</h3>${listings.length?listings.map(l=>`<p>#${l.id} · ${esc(l.title)} · ${esc(l.status)} · stock ${Number(l.quantity)} ${l.status==='archived'?'' : `<button class="outline" style="padding:5px 8px" onclick="archiveListing(${l.id})">Archive</button>`}</p>`).join(''):'<p class="muted">No listings yet.</p>'}
      <h3>Open RFQs</h3>${rfqs.length?rfqs.map(r=>`<p>#${r.id} · ${esc(r.title)} · <button class="outline" style="padding:5px 8px" onclick="openQuoteForm(${r.id})">Quote</button></p>`).join(''):'<p class="muted">No open RFQs.</p>'}
      <h3>Orders</h3>${orders.length?orders.map(o=>`<p>#${o.id} · ${esc(o.status)} · <button class="outline" style="padding:5px 8px" onclick="updateOrderStatus(${o.id})">Update</button></p>`).join(''):'<p class="muted">No orders yet.</p>'}
      <h3>Messages</h3>${messages.length?messages.map(m=>`<p>${esc(m.sender_name)}: ${esc(m.body)}</p>`).join(''):'<p class="muted">No messages yet.</p>'}`);
  }catch(e){toast(e.message)}
}

async function openBusinessProfile(){
  try{
    const business=await api('/me/business');
    showModal(`<h2>Business profile</h2><div class="field"><span>Business name</span><input id="businessName" value="${esc(business.business_name)}"></div><div class="field"><span>Description</span><textarea id="businessDescription" rows="4">${esc(business.description||'')}</textarea></div><div class="field"><span>Province</span><input id="businessProvince" value="${esc(business.province||'')}"></div><div class="field"><span>Town</span><input id="businessTown" value="${esc(business.town||'')}"></div><div class="field"><span>Address</span><input id="businessAddress" value="${esc(business.address||'')}"></div><div class="field"><span>Business type</span><input id="businessType" value="${esc(business.business_type||'')}"></div><button class="wide" onclick="submitBusinessProfile()">Save profile</button>`);
  }catch(e){toast(e.message)}
}
async function submitBusinessProfile(){
  try{
    await api('/me/business',{method:'PATCH',body:{business_name:document.getElementById('businessName').value,description:document.getElementById('businessDescription').value,province:document.getElementById('businessProvince').value||null,town:document.getElementById('businessTown').value||null,address:document.getElementById('businessAddress').value||null,business_type:document.getElementById('businessType').value||''}});
    hideAuth();toast('Business profile updated');
  }catch(e){toast(e.message)}
}

async function openListingForm(){
  try{
    const cats=await api('/categories');
    showModal(`<h2>Create listing</h2><div class="field"><span>Title</span><input id="listingTitle"></div><div class="field"><span>Description</span><textarea id="listingDescription" rows="4"></textarea></div><div class="field"><span>Type</span><select id="listingType"><option value="product">Product</option><option value="service">Service</option></select></div><div class="field"><span>Category</span><select id="listingCategory"><option value="">Uncategorised</option>${cats.map(c=>`<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></div><div class="field"><span>Price (blank for quote-only)</span><input id="listingPrice" type="number" min="0"></div><div class="field"><span>Quantity</span><input id="listingQty" type="number" min="0" value="0"></div><div class="field"><span>Location</span><input id="listingLocation"></div><button class="wide" onclick="submitListing()">Submit for review</button>`);
  }catch(e){toast(e.message)}
}
async function archiveListing(listingId){
  if(!confirm('Archive this listing?'))return
  try{await api('/me/listings/'+listingId,{method:'DELETE'});toast('Listing archived');openSellerDashboard()}catch(e){toast(e.message)}
}

async function submitListing(){
  try{
    const price=document.getElementById('listingPrice').value;
    const body={title:document.getElementById('listingTitle').value,description:document.getElementById('listingDescription').value,listing_type:document.getElementById('listingType').value,category_id:document.getElementById('listingCategory').value||null,price:price===''?null:Number(price),quantity:Number(document.getElementById('listingQty').value)||0,location:document.getElementById('listingLocation').value};
    const d=await api('/listings',{method:'POST',body});hideAuth();toast('Listing #'+d.id+' submitted for review');
  }catch(e){toast(e.message)}
}
function openQuoteForm(rfqId){showModal(`<h2>Quote RFQ #${rfqId}</h2><div class="field"><span>Price (PGK)</span><input id="quotePrice" type="number" min="0.01"></div><div class="field"><span>Quantity</span><input id="quoteQty" type="number" min="0"></div><div class="field"><span>Terms</span><textarea id="quoteTerms" rows="4"></textarea></div><button class="wide" onclick="submitQuote(${rfqId})">Send quote</button>`)}
async function submitQuote(rfqId){try{await api('/quotes',{method:'POST',body:{rfq_id:rfqId,price:Number(document.getElementById('quotePrice').value),quantity:Number(document.getElementById('quoteQty').value)||null,terms:document.getElementById('quoteTerms').value}});hideAuth();toast('Quote sent')}catch(e){toast(e.message)}}
async function acceptQuote(quoteId){try{await api('/quotes/'+quoteId+'/accept',{method:'POST'});toast('Quote accepted');openDashboard()}catch(e){toast(e.message)}}
function updateOrderStatus(orderId){showModal(`<h2>Update order #${orderId}</h2><div class="field"><span>Status</span><select id="orderStatus"><option>accepted</option><option>processing</option><option>packed</option><option>shipped</option><option>delivered</option><option>cancelled</option></select></div><div class="field"><span>Delivery reference</span><input id="deliveryReference"></div><button class="wide" onclick="submitOrderStatus(${orderId})">Update</button>`)}
async function submitOrderStatus(orderId){try{await api('/orders/'+orderId,{method:'PATCH',body:{status:document.getElementById('orderStatus').value,delivery_reference:document.getElementById('deliveryReference').value||null}});hideAuth();toast('Order updated')}catch(e){toast(e.message)}}

async function openAdminDashboard(){
  try{
    const [summary,users,listings]=await Promise.all([api('/admin/summary'),api('/admin/users'),api('/admin/listings')]);
    showModal(`<h2>Administrator dashboard</h2><p class="muted">${Object.entries(summary).map(([k,v])=>esc(k)+': '+v).join(' · ')}</p><h3>Users</h3>${users.map(u=>`<p>#${u.id} · ${esc(u.email)} · ${esc(u.role)} · ${u.verified?'verified':'pending'} ${u.role==='seller'?`<button class="outline" style="padding:5px 8px" onclick="verifyUser(${u.id})">Verify</button>`:''}</p>`).join('')}<h3>Listings</h3>${listings.map(l=>`<p>#${l.id} · ${esc(l.title)} · ${esc(l.status)} <button class="outline" style="padding:5px 8px" onclick="moderateListing(${l.id})">Moderate</button></p>`).join('')}`);
  }catch(e){toast(e.message)}
}
async function verifyUser(userId){try{await api('/admin/users/'+userId+'/verify?approved=true',{method:'PATCH'});toast('Seller verified');openAdminDashboard()}catch(e){toast(e.message)}}
function moderateListing(listingId){showModal(`<h2>Moderate listing #${listingId}</h2><div class="field"><span>Status</span><select id="listingStatus"><option value="active">Active</option><option value="rejected">Rejected</option><option value="suspended">Suspended</option></select></div><button class="wide" onclick="submitListingStatus(${listingId})">Save</button>`)}
async function submitListingStatus(listingId){try{await api('/admin/listings/'+listingId+'/status?status='+encodeURIComponent(document.getElementById('listingStatus').value),{method:'PATCH'});toast('Listing status updated');openAdminDashboard()}catch(e){toast(e.message)}}

load();
