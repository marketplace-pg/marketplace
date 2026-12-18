import os, sqlite3, hashlib, hmac, secrets, time
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Header, Query, UploadFile, File, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent.parent
DB = Path(os.getenv("BOXION_DB", BASE / "boxion.sqlite3"))
SECRET = os.getenv("BOXION_SECRET", "DEV-ONLY-CHANGE-ME-TO-A-LONG-RANDOM-SECRET")
ADMIN_EMAIL = os.getenv("BOXION_ADMIN_EMAIL", "admin@boxion.local").lower()
ADMIN_PASSWORD = os.getenv("BOXION_ADMIN_PASSWORD", "ChangeThis-Admin-Password-2026!")
app = FastAPI(title="BOXION PNG Marketplace API", version="0.1.0", description="Development starter for BOXION and PNG business activity reference data.")
cors_origins = [value.strip() for value in os.getenv(
    "BOXION_CORS_ORIGINS",
    "http://127.0.0.1:8000,http://localhost:8000",
).split(",") if value.strip()]
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=BASE/"frontend"), name="static")

def db():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    con=db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('buyer','seller','admin')), full_name TEXT NOT NULL, phone TEXT, created_at INTEGER NOT NULL, verified INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS businesses(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES users(id), business_name TEXT NOT NULL, description TEXT DEFAULT '', province TEXT, town TEXT, address TEXT, business_type TEXT DEFAULT '', verification_status TEXT NOT NULL DEFAULT 'pending', created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS sectors(code TEXT PRIMARY KEY, name TEXT NOT NULL, industry_group TEXT);
    CREATE TABLE IF NOT EXISTS categories(id TEXT PRIMARY KEY, sector_code TEXT NOT NULL REFERENCES sectors(code), name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS activities(id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id), name TEXT NOT NULL, status TEXT, notes TEXT);
    CREATE TABLE IF NOT EXISTS provinces(name TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL REFERENCES users(id), business_id INTEGER REFERENCES businesses(id), title TEXT NOT NULL, description TEXT NOT NULL, listing_type TEXT NOT NULL CHECK(listing_type IN ('product','service')), category_id TEXT REFERENCES categories(id), price REAL, currency TEXT NOT NULL DEFAULT 'PGK', unit TEXT DEFAULT 'each', quantity REAL DEFAULT 0, location TEXT, delivery_terms TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'pending', created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS rfqs(id INTEGER PRIMARY KEY, buyer_id INTEGER NOT NULL REFERENCES users(id), listing_id INTEGER REFERENCES listings(id), title TEXT NOT NULL, details TEXT NOT NULL, quantity REAL, target_price REAL, status TEXT NOT NULL DEFAULT 'open', created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY, rfq_id INTEGER NOT NULL REFERENCES rfqs(id), seller_id INTEGER NOT NULL REFERENCES users(id), price REAL NOT NULL, currency TEXT DEFAULT 'PGK', quantity REAL, terms TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'sent', created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, buyer_id INTEGER NOT NULL REFERENCES users(id), seller_id INTEGER NOT NULL REFERENCES users(id), listing_id INTEGER REFERENCES listings(id), quote_id INTEGER REFERENCES quotes(id), quantity REAL NOT NULL, unit_price REAL NOT NULL, currency TEXT DEFAULT 'PGK', total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'placed', payment_status TEXT NOT NULL DEFAULT 'unpaid', delivery_status TEXT NOT NULL DEFAULT 'not_dispatched', delivery_reference TEXT, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL REFERENCES users(id), recipient_id INTEGER NOT NULL REFERENCES users(id), listing_id INTEGER REFERENCES listings(id), body TEXT NOT NULL, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), reviewer_id INTEGER NOT NULL REFERENCES users(id), seller_id INTEGER NOT NULL REFERENCES users(id), rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT DEFAULT '', created_at INTEGER NOT NULL, UNIQUE(order_id,reviewer_id));
    CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, actor_id INTEGER, action TEXT NOT NULL, object_type TEXT, object_id INTEGER, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS districts(id TEXT PRIMARY KEY, province_name TEXT NOT NULL REFERENCES provinces(name), name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS llgs(id TEXT PRIMARY KEY, district_id TEXT NOT NULL REFERENCES districts(id), name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS wards(id TEXT PRIMARY KEY, llg_id TEXT NOT NULL REFERENCES llgs(id), name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS business_locations(id INTEGER PRIMARY KEY, business_id INTEGER NOT NULL REFERENCES businesses(id), province TEXT, district_id TEXT REFERENCES districts(id), llg_id TEXT REFERENCES llgs(id), ward_id TEXT REFERENCES wards(id), address TEXT, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS business_activities(business_id INTEGER NOT NULL REFERENCES businesses(id), activity_id TEXT NOT NULL REFERENCES activities(id), PRIMARY KEY(business_id,activity_id));
    CREATE TABLE IF NOT EXISTS disputes(id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), buyer_id INTEGER NOT NULL REFERENCES users(id), seller_id INTEGER NOT NULL REFERENCES users(id), category TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'submitted', resolution_notes TEXT DEFAULT '', resolution_decision TEXT DEFAULT '', refund_recommendation TEXT DEFAULT '', assigned_admin_id INTEGER REFERENCES users(id), created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS dispute_evidence(id INTEGER PRIMARY KEY, dispute_id INTEGER NOT NULL REFERENCES disputes(id), uploader_id INTEGER NOT NULL REFERENCES users(id), file_name TEXT NOT NULL, content_type TEXT NOT NULL, file_path TEXT NOT NULL, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS subscription_plans(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, price REAL NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'PGK', permissions TEXT DEFAULT '{}', listing_limit INTEGER, status TEXT NOT NULL DEFAULT 'active');
    CREATE TABLE IF NOT EXISTS subscriptions(id INTEGER PRIMARY KEY, business_id INTEGER NOT NULL REFERENCES businesses(id), plan_id INTEGER NOT NULL REFERENCES subscription_plans(id), status TEXT NOT NULL DEFAULT 'pending', provider_status TEXT NOT NULL DEFAULT 'unconfigured', started_at INTEGER, expires_at INTEGER, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), type TEXT NOT NULL, title TEXT NOT NULL, body TEXT DEFAULT '', object_type TEXT, object_id INTEGER, read_at INTEGER, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS login_attempts(id INTEGER PRIMARY KEY, email TEXT NOT NULL, successful INTEGER NOT NULL, ip_address TEXT, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS carts(id INTEGER PRIMARY KEY, buyer_id INTEGER NOT NULL UNIQUE REFERENCES users(id), created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS cart_items(id INTEGER PRIMARY KEY, cart_id INTEGER NOT NULL REFERENCES carts(id), listing_id INTEGER NOT NULL REFERENCES listings(id), quantity REAL NOT NULL CHECK(quantity>0), unit_price REAL NOT NULL, currency TEXT NOT NULL DEFAULT 'PGK', UNIQUE(cart_id,listing_id));
    CREATE INDEX IF NOT EXISTS idx_listings_status ON listings(status);
    CREATE INDEX IF NOT EXISTS idx_listings_seller ON listings(seller_id);
    CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id);
    CREATE INDEX IF NOT EXISTS idx_orders_seller ON orders(seller_id);
    CREATE INDEX IF NOT EXISTS idx_messages_participants ON messages(sender_id,recipient_id);
    CREATE INDEX IF NOT EXISTS idx_disputes_status ON disputes(status);
    """)
    # Seed classification tables from CSV files only when empty
    if con.execute("SELECT COUNT(*) FROM sectors").fetchone()[0] == 0:
        import csv
        with open(BASE/"database/sectors.csv",encoding="utf-8-sig") as f:
            con.executemany("INSERT INTO sectors VALUES(?,?,?)", [(r["sector_code"],r["sector_name"],r["industry_group"]) for r in csv.DictReader(f)])
        with open(BASE/"database/categories.csv",encoding="utf-8-sig") as f:
            con.executemany("INSERT INTO categories VALUES(?,?,?)", [(r["category_id"],r["sector_code"],r["category_name"]) for r in csv.DictReader(f)])
        with open(BASE/"database/activities.csv",encoding="utf-8-sig") as f:
            con.executemany("INSERT INTO activities VALUES(?,?,?,?,?)", [(r["activity_id"],r["category_id"],r["activity_name"],r["status"],r["notes"]) for r in csv.DictReader(f)])
        with open(BASE/"database/provinces.csv",encoding="utf-8-sig") as f:
            con.executemany("INSERT INTO provinces VALUES(?)", [(r["province_name"],) for r in csv.DictReader(f)])
    if not con.execute("SELECT 1 FROM users WHERE email=?",(ADMIN_EMAIL,)).fetchone():
        con.execute("INSERT INTO users(email,password_hash,role,full_name,created_at,verified) VALUES(?,?,?,?,?,1)",(ADMIN_EMAIL,hash_pw(ADMIN_PASSWORD),"admin","BOXION Administrator",int(time.time())))
    if con.execute("SELECT COUNT(*) FROM subscription_plans").fetchone()[0] == 0:
        con.executemany(
            "INSERT INTO subscription_plans(code,name,price,currency,listing_limit,status) VALUES(?,?,?,?,?,?)",
            [
                ("free","Free",0,"PGK",10,"active"),
                ("basic","Basic",0,"PGK",100,"active"),
                ("professional","Professional",0,"PGK",500,"active"),
                ("enterprise","Enterprise",0,"PGK",None,"active"),
            ],
        )
    con.commit(); con.close()

def hash_pw(pw):
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,240000)
    return salt.hex()+":"+digest.hex()
def check_pw(pw, stored):
    try:
        salt_hex,digest_hex=stored.split(":")
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt_hex),240000).hex(),digest_hex)
    except Exception: return False
def token_for(uid, role):
    payload=f"{uid}:{role}:{int(time.time())+86400}"
    sig=hmac.new(SECRET.encode(),payload.encode(),hashlib.sha256).hexdigest()
    import base64
    return base64.urlsafe_b64encode((payload+":"+sig).encode()).decode().rstrip("=")
def current_user(authorization: Optional[str]=Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Sign in required")
    import base64
    try:
        raw=base64.urlsafe_b64decode(authorization[7:]+"==").decode()
        uid,role,exp,sig=raw.split(":")
        payload=f"{uid}:{role}:{exp}"
        expected=hmac.new(SECRET.encode(),payload.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig,expected) or int(exp)<time.time(): raise ValueError()
        con=db(); u=con.execute("SELECT id,email,role,full_name,verified FROM users WHERE id=?",(int(uid),)).fetchone(); con.close()
        if not u or u["role"]!=role: raise ValueError()
        return dict(u)
    except Exception: raise HTTPException(401,"Invalid or expired token")
def admin(u=Depends(current_user)):
    if u["role"]!="admin": raise HTTPException(403,"Administrator access required")
    return u

class Register(BaseModel):
    email: str
    password: str = Field(min_length=10)
    role: str
    full_name: str
    phone: Optional[str]=None
    business_name: Optional[str]=None
    province: Optional[str]=None
    town: Optional[str]=None
    business_description: Optional[str]=""
class Login(BaseModel):
    email: str
    password: str
class ListingIn(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=8000)
    listing_type: str
    category_id: Optional[str]=None
    price: Optional[float]=Field(default=None, ge=0)
    currency: str="PGK"
    unit: str="each"
    quantity: float=Field(default=0, ge=0)
    location: Optional[str]=None
    delivery_terms: str=""
class RFQIn(BaseModel):
    listing_id: Optional[int]=None
    title: str
    details: str
    quantity: Optional[float]=None
    target_price: Optional[float]=None
class QuoteIn(BaseModel):
    rfq_id: int
    price: float = Field(gt=0)
    currency: str="PGK"
    quantity: Optional[float]=None
    terms: str=""
class OrderIn(BaseModel):
    listing_id: int
    quantity: float=Field(gt=0)
class MessageIn(BaseModel):
    recipient_id: int
    listing_id: Optional[int]=None
    body: str=Field(min_length=1,max_length=4000)
class ReviewIn(BaseModel):
    order_id: int
    rating: int=Field(ge=1,le=5)
    comment: str=""
class OrderStatusIn(BaseModel):
    status: str
    payment_status: Optional[str]=None
    delivery_status: Optional[str]=None
    delivery_reference: Optional[str]=None
class DisputeIn(BaseModel):
    order_id: int
    category: str
    description: str=Field(min_length=10,max_length=8000)
class DisputeStatusIn(BaseModel):
    status: str
    resolution_notes: str=""
    resolution_decision: str=""
    refund_recommendation: str=""
class CartItemIn(BaseModel):
    listing_id: int
    quantity: float=Field(gt=0)
class BusinessIn(BaseModel):
    business_name: str=Field(min_length=2,max_length=200)
    description: str=Field(default="",max_length=8000)
    province: Optional[str]=None
    town: Optional[str]=None
    address: Optional[str]=None
    business_type: str=Field(default="",max_length=200)
class BusinessLocationIn(BaseModel):
    province: Optional[str]=None
    district_id: Optional[str]=None
    llg_id: Optional[str]=None
    ward_id: Optional[str]=None
    address: Optional[str]=None
class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str=Field(min_length=10)
class ListingUpdateIn(BaseModel):
    title: str=Field(min_length=3,max_length=160)
    description: str=Field(min_length=10,max_length=8000)
    listing_type: str
    category_id: Optional[str]=None
    price: Optional[float]=Field(default=None,ge=0)
    currency: str="PGK"
    unit: str="each"
    quantity: float=Field(default=0,ge=0)
    location: Optional[str]=None
    delivery_terms: str=""

@app.on_event("startup")
def startup(): init_db()

@app.get("/")
def home(): return FileResponse(BASE/"frontend/index.html")

@app.get("/{page_name}.html", response_class=HTMLResponse)
def frontend_page(page_name: str):
    safe_name = Path(page_name).name
    page = BASE/"frontend"/f"{safe_name}.html"
    if not page.is_file():
        not_found = BASE/"frontend"/"404.html"
        return FileResponse(not_found, status_code=404)
    return FileResponse(page)
@app.get("/api/health")
def health(): return {"status":"ok","app":"BOXION","database":"SQLite","mode":"development"}
@app.post("/api/auth/register")
def register(x:Register):
    if x.role not in ("buyer","seller"): raise HTTPException(400,"Role must be buyer or seller")
    x.email=x.email.strip().lower()
    if "@" not in x.email or "." not in x.email.split("@")[-1]: raise HTTPException(400,"Valid email required")
    if not x.full_name.strip(): raise HTTPException(400,"Full name is required")
    if x.role=="seller" and not (x.business_name or "").strip():
        raise HTTPException(400,"Business name is required for seller accounts")
    con=db()
    try:
        cur=con.execute("INSERT INTO users(email,password_hash,role,full_name,phone,created_at) VALUES(?,?,?,?,?,?)",(x.email.lower(),hash_pw(x.password),x.role,x.full_name,x.phone,int(time.time())))
        uid=cur.lastrowid
        if x.role=="seller":
            if not x.business_name: raise HTTPException(400,"Business name is required for seller accounts")
            con.execute("INSERT INTO businesses(user_id,business_name,description,province,town,created_at) VALUES(?,?,?,?,?,?)",(uid,x.business_name,x.business_description,x.province,x.town,int(time.time())))
        con.commit()
        return {"message":"Account created. Seller business verification is pending where applicable.","access_token":token_for(uid,x.role),"token_type":"bearer","user_id":uid,"role":x.role}
    except sqlite3.IntegrityError: raise HTTPException(409,"Email already registered")
    finally: con.close()
@app.post("/api/auth/login")
def login(x:Login,request:Request):
    email=x.email.strip().lower()
    con=db()
    cutoff=int(time.time())-900
    failed=con.execute("SELECT COUNT(*) FROM login_attempts WHERE email=? AND successful=0 AND created_at>?",(email,cutoff)).fetchone()[0]
    if failed>=5:
        con.close()
        raise HTTPException(429,"Too many failed sign-in attempts. Try again later.")
    u=con.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
    valid=bool(u and check_pw(x.password,u["password_hash"]))
    con.execute("INSERT INTO login_attempts(email,successful,ip_address,created_at) VALUES(?,?,?,?)",(email,1 if valid else 0,request.client.host if request.client else None,int(time.time())))
    con.commit()
    if not valid:
        con.close()
        raise HTTPException(401,"Incorrect email or password")
    result={"access_token":token_for(u["id"],u["role"]),"token_type":"bearer","user":{"id":u["id"],"email":u["email"],"role":u["role"],"full_name":u["full_name"]}}
    con.close()
    return result
@app.get("/api/me")
def me(u=Depends(current_user)): return u

@app.post("/api/me/password")
def change_password(x:PasswordChangeIn,u=Depends(current_user)):
    con=db()
    user=con.execute("SELECT password_hash FROM users WHERE id=?",(u["id"],)).fetchone()
    if not user or not check_pw(x.current_password,user["password_hash"]):
        con.close(); raise HTTPException(401,"Current password is incorrect")
    con.execute("UPDATE users SET password_hash=? WHERE id=?",(hash_pw(x.new_password),u["id"]))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",
                (u["id"],"password_changed","user",u["id"],int(time.time())))
    con.execute("INSERT INTO notifications(user_id,type,title,body,object_type,object_id,created_at) VALUES(?,?,?,?,?,?,?)",
                (u["id"],"security","Password changed","Your account password was changed.","user",u["id"],int(time.time())))
    con.commit(); con.close()
    return {"status":"updated"}

@app.get("/api/me/business")
def get_my_business(u=Depends(current_user)):
    con=db()
    if u["role"]!="seller": con.close(); raise HTTPException(403,"Seller account required")
    business=con.execute("SELECT * FROM businesses WHERE user_id=?",(u["id"],)).fetchone()
    if not business: con.close(); raise HTTPException(404,"Business profile not found")
    locations=[dict(r) for r in con.execute("SELECT * FROM business_locations WHERE business_id=? ORDER BY id",(business["id"],))]
    con.close(); result=dict(business); result["locations"]=locations
    return result

@app.patch("/api/me/business")
def update_my_business(x:BusinessIn,u=Depends(current_user)):
    con=db()
    if u["role"]!="seller": con.close(); raise HTTPException(403,"Seller account required")
    business=con.execute("SELECT id FROM businesses WHERE user_id=?",(u["id"],)).fetchone()
    if not business: con.close(); raise HTTPException(404,"Business profile not found")
    if x.province:
        if not con.execute("SELECT 1 FROM provinces WHERE name=?",(x.province,)).fetchone():
            con.close(); raise HTTPException(400,"Unknown province")
    con.execute("""UPDATE businesses SET business_name=?,description=?,province=?,town=?,address=?,business_type=? WHERE id=?""",
                (x.business_name,x.description,x.province,x.town,x.address,x.business_type,business["id"]))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",
                (u["id"],"business_profile_updated","business",business["id"],int(time.time())))
    con.commit(); con.close()
    return {"id":business["id"],"status":"updated"}

@app.post("/api/me/business/locations")
def add_business_location(x:BusinessLocationIn,u=Depends(current_user)):
    con=db()
    if u["role"]!="seller": con.close(); raise HTTPException(403,"Seller account required")
    business=con.execute("SELECT id FROM businesses WHERE user_id=?",(u["id"],)).fetchone()
    if not business: con.close(); raise HTTPException(404,"Business profile not found")
    if x.province and not con.execute("SELECT 1 FROM provinces WHERE name=?",(x.province,)).fetchone():
        con.close(); raise HTTPException(400,"Unknown province")
    if x.district_id and not con.execute("SELECT 1 FROM districts WHERE id=?",(x.district_id,)).fetchone():
        con.close(); raise HTTPException(400,"Unknown district")
    if x.llg_id and not con.execute("SELECT 1 FROM llgs WHERE id=?",(x.llg_id,)).fetchone():
        con.close(); raise HTTPException(400,"Unknown LLG")
    cur=con.execute("""INSERT INTO business_locations(business_id,province,district_id,llg_id,ward_id,address,created_at)
                       VALUES(?,?,?,?,?,?,?)""",
                    (business["id"],x.province,x.district_id,x.llg_id,x.ward_id,x.address,int(time.time())))
    con.commit(); lid=cur.lastrowid; con.close()
    return {"id":lid,"status":"created"}

@app.get("/api/sectors")
def get_sectors():
    con=db(); rows=[dict(r) for r in con.execute("SELECT * FROM sectors ORDER BY code")]; con.close(); return rows
@app.get("/api/categories")
def get_categories(sector_code:Optional[str]=None):
    con=db()
    q="SELECT c.id,c.name,c.sector_code,s.name AS sector_name FROM categories c JOIN sectors s ON s.code=c.sector_code"
    rows=[dict(r) for r in con.execute(q+(" WHERE c.sector_code=?" if sector_code else "")+" ORDER BY s.code,c.id",((sector_code,) if sector_code else ()))]; con.close(); return rows
@app.get("/api/activities")
def get_activities(category_id:Optional[str]=None, q:Optional[str]=None):
    con=db(); sql="SELECT a.id,a.name,a.category_id,c.name AS category_name FROM activities a JOIN categories c ON c.id=a.category_id WHERE 1=1"; args=[]
    if category_id: sql+=" AND a.category_id=?"; args.append(category_id)
    if q: sql+=" AND a.name LIKE ?"; args.append("%"+q+"%")
    rows=[dict(r) for r in con.execute(sql+" ORDER BY a.name",args)]; con.close(); return rows
@app.get("/api/provinces")
def get_provinces():
    con=db(); rows=[r["name"] for r in con.execute("SELECT name FROM provinces ORDER BY name")]; con.close(); return rows

@app.get("/api/search")
def shared_search(q:str=Query(...,min_length=1),limit:int=Query(50,ge=1,le=100)):
    con=db(); term="%"+q+"%"
    listings=[dict(r) for r in con.execute("""SELECT l.id,l.title,l.description,l.listing_type,l.price,l.currency,l.location,
                                             b.business_name,u.full_name
                                             FROM listings l JOIN users u ON u.id=l.seller_id
                                             LEFT JOIN businesses b ON b.user_id=u.id
                                             WHERE l.status='active' AND
                                             (l.title LIKE ? OR l.description LIKE ? OR b.business_name LIKE ?)
                                             ORDER BY l.created_at DESC LIMIT ?""",(term,term,term,limit))]
    activities=[dict(r) for r in con.execute("""SELECT a.id,a.name,a.category_id,c.name AS category_name
                                               FROM activities a JOIN categories c ON c.id=a.category_id
                                               WHERE a.name LIKE ? OR c.name LIKE ?
                                               ORDER BY a.name LIMIT ?""",(term,term,limit))]
    businesses=[dict(r) for r in con.execute("""SELECT id,business_name,province,town,verification_status
                                                FROM businesses
                                                WHERE business_name LIKE ? OR province LIKE ? OR town LIKE ?
                                                ORDER BY business_name LIMIT ?""",(term,term,term,limit))]
    con.close()
    return {"query":q,"listings":listings,"activities":activities,"businesses":businesses}

@app.get("/api/payments/status")
def payment_status():
    return {
        "provider":"not_configured",
        "live_processing":False,
        "sandbox":False,
        "mode":"record_only",
        "notice":"No payment provider is connected. Orders remain demo records and no funds are collected.",
    }
@app.get("/api/districts")
def get_districts(province:Optional[str]=None):
    con=db()
    if province:
        rows=[dict(r) for r in con.execute("SELECT * FROM districts WHERE province_name=? ORDER BY name",(province,))]
    else:
        rows=[dict(r) for r in con.execute("SELECT * FROM districts ORDER BY province_name,name")]
    con.close(); return rows
@app.get("/api/llgs")
def get_llgs(district_id:Optional[str]=None):
    con=db()
    if district_id:
        rows=[dict(r) for r in con.execute("SELECT * FROM llgs WHERE district_id=? ORDER BY name",(district_id,))]
    else:
        rows=[dict(r) for r in con.execute("SELECT * FROM llgs ORDER BY name")]
    con.close(); return rows

@app.get("/api/listings")
def search_listings(q:Optional[str]=None, category_id:Optional[str]=None, listing_type:Optional[str]=None, province:Optional[str]=None, limit:int=Query(50,ge=1,le=100)):
    sql="""SELECT l.*,u.full_name,b.business_name FROM listings l JOIN users u ON u.id=l.seller_id LEFT JOIN businesses b ON b.user_id=u.id WHERE l.status='active'"""
    args=[]
    if q: sql+=" AND (l.title LIKE ? OR l.description LIKE ? OR b.business_name LIKE ?)"; args += [f"%{q}%"]*3
    if category_id: sql+=" AND l.category_id=?"; args.append(category_id)
    if listing_type: sql+=" AND l.listing_type=?"; args.append(listing_type)
    if province: sql+=" AND (l.location LIKE ? OR b.province LIKE ?)"; args += [f"%{province}%"]*2
    sql+=" ORDER BY l.created_at DESC LIMIT ?"; args.append(limit)
    con=db(); rows=[dict(r) for r in con.execute(sql,args)]; con.close(); return rows
@app.post("/api/listings")
def create_listing(x:ListingIn,u=Depends(current_user)):
    if u["role"]!="seller": raise HTTPException(403,"Seller account required")
    if x.listing_type not in ("product","service"): raise HTTPException(400,"listing_type must be product or service")
    con=db()
    if x.category_id and not con.execute("SELECT 1 FROM categories WHERE id=?",(x.category_id,)).fetchone(): con.close(); raise HTTPException(400,"Unknown category")
    b=con.execute("SELECT id FROM businesses WHERE user_id=?",(u["id"],)).fetchone()
    cur=con.execute("INSERT INTO listings(seller_id,business_id,title,description,listing_type,category_id,price,currency,unit,quantity,location,delivery_terms,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(u["id"],b["id"] if b else None,x.title,x.description,x.listing_type,x.category_id,x.price,x.currency,x.unit,x.quantity,x.location,x.delivery_terms,int(time.time())))
    con.commit(); lid=cur.lastrowid; con.close()
    return {"id":lid,"status":"pending","message":"Listing submitted for administrator review."}
@app.get("/api/me/listings")
def my_listings(u=Depends(current_user)):
    if u["role"]!="seller": raise HTTPException(403,"Seller account required")
    con=db(); rows=[dict(r) for r in con.execute("SELECT * FROM listings WHERE seller_id=? ORDER BY created_at DESC",(u["id"],))]; con.close()
    return rows

@app.patch("/api/me/listings/{listing_id}")
def update_my_listing(listing_id:int,x:ListingUpdateIn,u=Depends(current_user)):
    if u["role"]!="seller": raise HTTPException(403,"Seller account required")
    if x.listing_type not in ("product","service"): raise HTTPException(400,"listing_type must be product or service")
    con=db()
    listing=con.execute("SELECT id,status FROM listings WHERE id=? AND seller_id=?",(listing_id,u["id"])).fetchone()
    if not listing: con.close(); raise HTTPException(404,"Listing not found")
    if x.category_id and not con.execute("SELECT 1 FROM categories WHERE id=?",(x.category_id,)).fetchone():
        con.close(); raise HTTPException(400,"Unknown category")
    con.execute("""UPDATE listings SET title=?,description=?,listing_type=?,category_id=?,price=?,currency=?,
                   unit=?,quantity=?,location=?,delivery_terms=?,status='pending' WHERE id=?""",
                (x.title,x.description,x.listing_type,x.category_id,x.price,x.currency,x.unit,x.quantity,x.location,x.delivery_terms,listing_id))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",
                (u["id"],"listing_updated","listing",listing_id,int(time.time())))
    con.commit(); con.close()
    return {"id":listing_id,"status":"pending","message":"Listing changes submitted for administrator review."}

@app.delete("/api/me/listings/{listing_id}")
def archive_my_listing(listing_id:int,u=Depends(current_user)):
    if u["role"]!="seller": raise HTTPException(403,"Seller account required")
    con=db()
    listing=con.execute("SELECT id FROM listings WHERE id=? AND seller_id=?",(listing_id,u["id"])).fetchone()
    if not listing: con.close(); raise HTTPException(404,"Listing not found")
    con.execute("UPDATE listings SET status='archived' WHERE id=?",(listing_id,))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",
                (u["id"],"listing_archived","listing",listing_id,int(time.time())))
    con.commit(); con.close()
    return {"id":listing_id,"status":"archived"}
@app.get("/api/listings/{listing_id}")
def listing_detail(listing_id:int):
    con=db(); row=con.execute("SELECT l.*,u.full_name,b.business_name,b.province,b.town FROM listings l JOIN users u ON u.id=l.seller_id LEFT JOIN businesses b ON b.user_id=u.id WHERE l.id=? AND l.status='active'",(listing_id,)).fetchone(); con.close()
    if not row: raise HTTPException(404,"Listing not found")
    return dict(row)

@app.post("/api/rfqs")
def create_rfq(x:RFQIn,u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db(); cur=con.execute("INSERT INTO rfqs(buyer_id,listing_id,title,details,quantity,target_price,created_at) VALUES(?,?,?,?,?,?,?)",(u["id"],x.listing_id,x.title,x.details,x.quantity,x.target_price,int(time.time())))
    con.commit(); rid=cur.lastrowid; con.close(); return {"id":rid,"status":"open"}
@app.get("/api/rfqs")
def list_rfqs(u=Depends(current_user)):
    con=db()
    if u["role"]=="admin": rows=con.execute("SELECT r.*,u.full_name FROM rfqs r JOIN users u ON u.id=r.buyer_id ORDER BY r.created_at DESC").fetchall()
    elif u["role"]=="buyer": rows=con.execute("SELECT * FROM rfqs WHERE buyer_id=? ORDER BY created_at DESC",(u["id"],)).fetchall()
    else: rows=con.execute("SELECT r.*,u.full_name FROM rfqs r JOIN users u ON u.id=r.buyer_id WHERE r.status='open' ORDER BY r.created_at DESC").fetchall()
    con.close(); return [dict(r) for r in rows]
@app.post("/api/quotes")
def send_quote(x:QuoteIn,u=Depends(current_user)):
    if u["role"]!="seller": raise HTTPException(403,"Seller account required")
    con=db(); rfq=con.execute("SELECT id FROM rfqs WHERE id=? AND status='open'",(x.rfq_id,)).fetchone()
    if not rfq: con.close(); raise HTTPException(404,"Open RFQ not found")
    cur=con.execute("INSERT INTO quotes(rfq_id,seller_id,price,currency,quantity,terms,created_at) VALUES(?,?,?,?,?,?,?)",(x.rfq_id,u["id"],x.price,x.currency,x.quantity,x.terms,int(time.time())))
    con.commit(); qid=cur.lastrowid; con.close(); return {"id":qid,"status":"sent"}

@app.post("/api/quotes/{quote_id}/accept")
def accept_quote(quote_id:int,u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db()
    quote=con.execute("""SELECT q.*,r.buyer_id FROM quotes q JOIN rfqs r ON r.id=q.rfq_id
                         WHERE q.id=? AND q.status='sent'""",(quote_id,)).fetchone()
    if not quote: con.close(); raise HTTPException(404,"Sent quote not found")
    if quote["buyer_id"]!=u["id"]: con.close(); raise HTTPException(403,"This quote belongs to another buyer")
    con.execute("UPDATE quotes SET status='accepted' WHERE id=?",(quote_id,))
    con.execute("UPDATE rfqs SET status='quoted' WHERE id=?",(quote["rfq_id"],))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",(u["id"],"quote_accepted","quote",quote_id,int(time.time())))
    con.commit(); con.close()
    return {"quote_id":quote_id,"status":"accepted"}

@app.get("/api/quotes")
def list_quotes(u=Depends(current_user)):
    con=db()
    if u["role"]=="admin":
        rows=con.execute("""SELECT q.*,r.title AS rfq_title,r.buyer_id,s.full_name AS seller_name
                            FROM quotes q JOIN rfqs r ON r.id=q.rfq_id JOIN users s ON s.id=q.seller_id
                            ORDER BY q.created_at DESC""").fetchall()
    elif u["role"]=="seller":
        rows=con.execute("""SELECT q.*,r.title AS rfq_title,r.buyer_id
                            FROM quotes q JOIN rfqs r ON r.id=q.rfq_id
                            WHERE q.seller_id=? ORDER BY q.created_at DESC""",(u["id"],)).fetchall()
    else:
        rows=con.execute("""SELECT q.*,r.title AS rfq_title,s.full_name AS seller_name
                            FROM quotes q JOIN rfqs r ON r.id=q.rfq_id JOIN users s ON s.id=q.seller_id
                            WHERE r.buyer_id=? ORDER BY q.created_at DESC""",(u["id"],)).fetchall()
    con.close()
    return [dict(r) for r in rows]

@app.post("/api/orders")
def place_order(x:OrderIn,u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db(); l=con.execute("SELECT * FROM listings WHERE id=? AND status='active'",(x.listing_id,)).fetchone()
    if not l: con.close(); raise HTTPException(404,"Active listing not found")
    if l["seller_id"]==u["id"]: con.close(); raise HTTPException(400,"Cannot order your own listing")
    if l["price"] is None: con.close(); raise HTTPException(400,"Request a quotation for this listing")
    if l["quantity"] and x.quantity>l["quantity"]: con.close(); raise HTTPException(400,"Requested quantity exceeds listed stock")
    total=x.quantity*l["price"]
    cur=con.execute("INSERT INTO orders(buyer_id,seller_id,listing_id,quantity,unit_price,currency,total,created_at) VALUES(?,?,?,?,?,?,?,?)",(u["id"],l["seller_id"],l["id"],x.quantity,l["price"],l["currency"],total,int(time.time())))
    con.execute("UPDATE listings SET quantity=MAX(0,quantity-?) WHERE id=?",(x.quantity,l["id"]))
    con.commit(); oid=cur.lastrowid; con.close()
    return {"id":oid,"total":total,"currency":l["currency"],"status":"placed","payment_status":"unpaid","notice":"Demo order record only. No payment has been collected."}
@app.get("/api/orders")
def orders(u=Depends(current_user)):
    con=db()
    if u["role"]=="admin": rows=con.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    elif u["role"]=="buyer": rows=con.execute("SELECT * FROM orders WHERE buyer_id=? ORDER BY created_at DESC",(u["id"],)).fetchall()
    else: rows=con.execute("SELECT * FROM orders WHERE seller_id=? ORDER BY created_at DESC",(u["id"],)).fetchall()
    con.close(); return [dict(r) for r in rows]

@app.patch("/api/orders/{order_id}")
def update_order(order_id:int,x:OrderStatusIn,u=Depends(current_user)):
    con=db()
    order=con.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
    if not order: con.close(); raise HTTPException(404,"Order not found")
    if u["role"]!="admin" and u["id"] not in (order["buyer_id"],order["seller_id"]):
        con.close(); raise HTTPException(403,"Order access denied")
    allowed_statuses={"placed","accepted","processing","packed","shipped","delivered","completed","cancelled"}
    if x.status not in allowed_statuses: con.close(); raise HTTPException(400,"Invalid order status")
    if u["role"]=="buyer" and x.status!="cancelled": con.close(); raise HTTPException(403,"Buyers can only cancel orders")
    if u["role"]=="seller" and x.status not in {"accepted","processing","packed","shipped","delivered","cancelled"}:
        con.close(); raise HTTPException(403,"Invalid seller order status")
    if order["status"] in {"delivered","completed","cancelled"}:
        con.close(); raise HTTPException(400,"A finalised order status cannot be changed")
    if x.payment_status is not None:
        if u["role"]!="admin": con.close(); raise HTTPException(403,"Only administrators may update payment status")
        if x.payment_status not in {"unpaid","pending","paid","refunded","failed"}:
            con.close(); raise HTTPException(400,"Invalid payment status")
    con.execute("""UPDATE orders SET status=?,
                   payment_status=COALESCE(?,payment_status),
                   delivery_status=COALESCE(?,delivery_status),
                   delivery_reference=COALESCE(?,delivery_reference)
                   WHERE id=?""",(x.status,x.payment_status,x.delivery_status,x.delivery_reference,order_id))
    if x.status=="cancelled" and order["listing_id"]:
        con.execute("UPDATE listings SET quantity=quantity+? WHERE id=?",(order["quantity"],order["listing_id"]))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",(u["id"],"order_status:"+x.status,"order",order_id,int(time.time())))
    con.commit(); con.close()
    return {"order_id":order_id,"status":x.status}

@app.get("/api/cart")
def get_cart(u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db()
    cart=con.execute("SELECT id FROM carts WHERE buyer_id=?",(u["id"],)).fetchone()
    if not cart:
        con.close(); return {"items":[],"total":0,"currency":"PGK"}
    rows=con.execute("""SELECT ci.*,l.title,l.status FROM cart_items ci
                        JOIN listings l ON l.id=ci.listing_id
                        WHERE ci.cart_id=? ORDER BY ci.id""",(cart["id"],)).fetchall()
    con.close(); items=[dict(r) for r in rows]
    return {"items":items,"total":round(sum(r["quantity"]*r["unit_price"] for r in items),2),"currency":"PGK"}

@app.post("/api/cart/items")
def add_cart_item(x:CartItemIn,u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db()
    listing=con.execute("SELECT * FROM listings WHERE id=? AND status='active'",(x.listing_id,)).fetchone()
    if not listing: con.close(); raise HTTPException(404,"Active listing not found")
    if listing["seller_id"]==u["id"]: con.close(); raise HTTPException(400,"Cannot add your own listing")
    if listing["price"] is None: con.close(); raise HTTPException(400,"Request a quotation for this listing")
    if listing["quantity"] and x.quantity>listing["quantity"]: con.close(); raise HTTPException(400,"Requested quantity exceeds listed stock")
    cart=con.execute("SELECT id FROM carts WHERE buyer_id=?",(u["id"],)).fetchone()
    now=int(time.time())
    if not cart:
        cur=con.execute("INSERT INTO carts(buyer_id,created_at,updated_at) VALUES(?,?,?)",(u["id"],now,now))
        cart_id=cur.lastrowid
    else:
        cart_id=cart["id"]
    con.execute("""INSERT INTO cart_items(cart_id,listing_id,quantity,unit_price,currency)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(cart_id,listing_id) DO UPDATE SET quantity=excluded.quantity,unit_price=excluded.unit_price""",
                (cart_id,x.listing_id,x.quantity,listing["price"],listing["currency"]))
    con.execute("UPDATE carts SET updated_at=? WHERE id=?",(now,cart_id))
    con.commit(); con.close()
    return {"listing_id":x.listing_id,"quantity":x.quantity,"status":"added"}

@app.delete("/api/cart/items/{listing_id}")
def remove_cart_item(listing_id:int,u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db()
    cart=con.execute("SELECT id FROM carts WHERE buyer_id=?",(u["id"],)).fetchone()
    if not cart: con.close(); raise HTTPException(404,"Cart not found")
    cur=con.execute("DELETE FROM cart_items WHERE cart_id=? AND listing_id=?",(cart["id"],listing_id))
    con.commit(); con.close()
    if cur.rowcount==0: raise HTTPException(404,"Cart item not found")
    return {"listing_id":listing_id,"status":"removed"}

@app.post("/api/cart/checkout")
def checkout_cart(u=Depends(current_user)):
    if u["role"]!="buyer": raise HTTPException(403,"Buyer account required")
    con=db()
    try:
        con.execute("BEGIN")
        cart=con.execute("SELECT id FROM carts WHERE buyer_id=?",(u["id"],)).fetchone()
        if not cart: raise HTTPException(400,"Cart is empty")
        items=con.execute("""SELECT ci.*,l.seller_id,l.status,l.quantity AS stock,l.price,l.currency
                             FROM cart_items ci JOIN listings l ON l.id=ci.listing_id
                             WHERE ci.cart_id=?""",(cart["id"],)).fetchall()
        if not items: raise HTTPException(400,"Cart is empty")
        created=[]
        for item in items:
            if item["status"]!="active": raise HTTPException(400,"A cart listing is no longer active")
            if item["stock"] and item["quantity"]>item["stock"]: raise HTTPException(400,"Cart quantity exceeds stock")
            total=round(item["quantity"]*item["unit_price"],2)
            cur=con.execute("INSERT INTO orders(buyer_id,seller_id,listing_id,quantity,unit_price,currency,total,created_at) VALUES(?,?,?,?,?,?,?,?)",
                            (u["id"],item["seller_id"],item["listing_id"],item["quantity"],item["unit_price"],item["currency"],total,int(time.time())))
            con.execute("UPDATE listings SET quantity=MAX(0,quantity-?) WHERE id=?",(item["quantity"],item["listing_id"]))
            created.append({"id":cur.lastrowid,"total":total,"currency":item["currency"]})
        con.execute("DELETE FROM cart_items WHERE cart_id=?",(cart["id"],))
        con.commit()
        return {"orders":created,"message":"Demo checkout recorded. No payment was collected.","payment_status":"unpaid"}
    except HTTPException:
        con.rollback(); raise
    except Exception:
        con.rollback(); raise
    finally:
        con.close()

@app.post("/api/messages")
def send_message(x:MessageIn,u=Depends(current_user)):
    con=db()
    if x.recipient_id==u["id"]: con.close(); raise HTTPException(400,"Cannot send a message to yourself")
    if not con.execute("SELECT 1 FROM users WHERE id=?",(x.recipient_id,)).fetchone(): con.close(); raise HTTPException(404,"Recipient not found")
    cur=con.execute("INSERT INTO messages(sender_id,recipient_id,listing_id,body,created_at) VALUES(?,?,?,?,?)",(u["id"],x.recipient_id,x.listing_id,x.body,int(time.time())))
    con.commit(); mid=cur.lastrowid; con.close(); return {"id":mid,"status":"sent"}
@app.get("/api/messages")
def inbox(u=Depends(current_user)):
    con=db(); rows=con.execute("SELECT m.*,s.full_name AS sender_name,r.full_name AS recipient_name FROM messages m JOIN users s ON s.id=m.sender_id JOIN users r ON r.id=m.recipient_id WHERE sender_id=? OR recipient_id=? ORDER BY created_at DESC",(u["id"],u["id"])).fetchall(); con.close(); return [dict(r) for r in rows]

@app.post("/api/reviews")
def review(x:ReviewIn,u=Depends(current_user)):
    con=db(); o=con.execute("SELECT * FROM orders WHERE id=? AND buyer_id=? AND status IN ('delivered','completed')",(x.order_id,u["id"])).fetchone()
    if not o: con.close(); raise HTTPException(400,"Only completed orders can be reviewed")
    if con.execute("SELECT 1 FROM reviews WHERE order_id=? AND reviewer_id=?",(x.order_id,u["id"])).fetchone():
        con.close(); raise HTTPException(409,"A review already exists for this order")
    try:
        cur=con.execute("INSERT INTO reviews(order_id,reviewer_id,seller_id,rating,comment,created_at) VALUES(?,?,?,?,?,?)",(x.order_id,u["id"],o["seller_id"],x.rating,x.comment,int(time.time())))
        con.commit(); rid=cur.lastrowid; con.close(); return {"id":rid}
    except sqlite3.IntegrityError:
        con.close(); raise HTTPException(409,"A review already exists for this eligible order")

@app.post("/api/disputes")
def create_dispute(x:DisputeIn,u=Depends(current_user)):
    categories={"product_not_received","incorrect_product","damaged_product","quality_concern","payment_disagreement","delivery_disagreement","seller_misconduct","buyer_misconduct","other"}
    if x.category not in categories: raise HTTPException(400,"Invalid dispute category")
    con=db()
    order=con.execute("SELECT * FROM orders WHERE id=?",(x.order_id,)).fetchone()
    if not order: con.close(); raise HTTPException(404,"Order not found")
    if u["id"] not in (order["buyer_id"],order["seller_id"]): con.close(); raise HTTPException(403,"Dispute access denied")
    buyer_id,seller_id=order["buyer_id"],order["seller_id"]
    now=int(time.time())
    cur=con.execute("INSERT INTO disputes(order_id,buyer_id,seller_id,category,description,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",(x.order_id,buyer_id,seller_id,x.category,x.description,"submitted",now,now))
    con.commit(); did=cur.lastrowid; con.close(); return {"id":did,"status":"submitted"}

@app.get("/api/disputes")
def list_disputes(u=Depends(current_user)):
    con=db()
    if u["role"]=="admin":
        rows=con.execute("SELECT * FROM disputes ORDER BY created_at DESC").fetchall()
    else:
        rows=con.execute("SELECT * FROM disputes WHERE buyer_id=? OR seller_id=? ORDER BY created_at DESC",(u["id"],u["id"])).fetchall()
    con.close(); return [dict(r) for r in rows]

@app.patch("/api/admin/disputes/{dispute_id}")
def update_dispute(dispute_id:int,x:DisputeStatusIn,u=Depends(admin)):
    allowed={"submitted","under_review","awaiting_evidence","awaiting_response","resolved","rejected","closed"}
    if x.status not in allowed: raise HTTPException(400,"Invalid dispute status")
    con=db(); cur=con.execute("""UPDATE disputes SET status=?,resolution_notes=?,resolution_decision=?,
                                 refund_recommendation=?,assigned_admin_id=COALESCE(assigned_admin_id,?),updated_at=? WHERE id=?""",
                              (x.status,x.resolution_notes,x.resolution_decision,x.refund_recommendation,u["id"],int(time.time()),dispute_id))
    if cur.rowcount==0: con.close(); raise HTTPException(404,"Dispute not found")
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",(u["id"],"dispute_status:"+x.status,"dispute",dispute_id,int(time.time())))
    con.commit(); con.close(); return {"id":dispute_id,"status":x.status}

@app.post("/api/disputes/{dispute_id}/evidence")
async def upload_dispute_evidence(dispute_id:int,file:UploadFile=File(...),u=Depends(current_user)):
    allowed={"application/pdf","image/jpeg","image/png","text/plain"}
    if file.content_type not in allowed:
        raise HTTPException(400,"Allowed evidence types: PDF, JPEG, PNG or text")
    content=await file.read(5*1024*1024+1)
    if len(content)>5*1024*1024:
        raise HTTPException(413,"Evidence file exceeds 5 MB")
    con=db()
    dispute=con.execute("SELECT * FROM disputes WHERE id=?",(dispute_id,)).fetchone()
    if not dispute:
        con.close(); raise HTTPException(404,"Dispute not found")
    if u["role"]!="admin" and u["id"] not in (dispute["buyer_id"],dispute["seller_id"]):
        con.close(); raise HTTPException(403,"Dispute access denied")
    upload_dir=BASE/"storage"/"dispute_evidence"
    upload_dir.mkdir(parents=True,exist_ok=True)
    safe_name=secrets.token_hex(16)
    file_path=upload_dir/(safe_name+Path(file.filename or "evidence").suffix.lower())
    file_path.write_bytes(content)
    cur=con.execute("INSERT INTO dispute_evidence(dispute_id,uploader_id,file_name,content_type,file_path,created_at) VALUES(?,?,?,?,?,?)",
                    (dispute_id,u["id"],file.filename or "evidence",file.content_type,str(file_path),int(time.time())))
    con.commit(); evidence_id=cur.lastrowid; con.close()
    return {"id":evidence_id,"file_name":file.filename,"status":"uploaded"}

@app.get("/api/notifications")
def notifications(u=Depends(current_user)):
    con=db(); rows=con.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 100",(u["id"],)).fetchall(); con.close()
    return [dict(r) for r in rows]

@app.patch("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id:int,u=Depends(current_user)):
    con=db()
    cur=con.execute("UPDATE notifications SET read_at=? WHERE id=? AND user_id=?",(int(time.time()),notification_id,u["id"]))
    if cur.rowcount==0:
        con.close(); raise HTTPException(404,"Notification not found")
    con.commit(); con.close(); return {"id":notification_id,"read":True}

@app.get("/api/admin/analytics")
def admin_analytics(u=Depends(admin)):
    con=db()
    count=lambda table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    analytics={
        "data_basis":"actual_database_records",
        "users":count("users"),
        "businesses":count("businesses"),
        "active_listings":con.execute("SELECT COUNT(*) FROM listings WHERE status='active'").fetchone()[0],
        "pending_listings":con.execute("SELECT COUNT(*) FROM listings WHERE status='pending'").fetchone()[0],
        "rfqs":count("rfqs"),
        "quotes":count("quotes"),
        "orders":count("orders"),
        "reviews":count("reviews"),
        "disputes":count("disputes"),
        "businesses_by_province":[dict(r) for r in con.execute("SELECT province,COUNT(*) AS count FROM businesses WHERE province IS NOT NULL GROUP BY province ORDER BY count DESC,province")],
        "orders_by_status":[dict(r) for r in con.execute("SELECT status,COUNT(*) AS count FROM orders GROUP BY status ORDER BY status")],
        "listings_by_category":[dict(r) for r in con.execute("SELECT COALESCE(category_id,'uncategorised') AS category_id,COUNT(*) AS count FROM listings GROUP BY category_id ORDER BY count DESC")],
    }
    con.close(); return analytics

@app.get("/api/admin/summary")
def admin_summary(u=Depends(admin)):
    con=db()
    out={t:con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ["users","businesses","listings","rfqs","quotes","orders","messages","reviews"]}
    out["pending_listings"]=con.execute("SELECT COUNT(*) FROM listings WHERE status='pending'").fetchone()[0]
    out["pending_verifications"]=con.execute("SELECT COUNT(*) FROM businesses WHERE verification_status='pending'").fetchone()[0]
    con.close(); return out
@app.get("/api/admin/users")
def admin_users(u=Depends(admin)):
    con=db(); rows=[dict(r) for r in con.execute("SELECT id,email,role,full_name,phone,verified,created_at FROM users ORDER BY created_at DESC")]; con.close(); return rows
@app.patch("/api/admin/users/{user_id}/verify")
def verify_user(user_id:int,approved:bool=True,u=Depends(admin)):
    con=db(); row=con.execute("SELECT id FROM users WHERE id=?",(user_id,)).fetchone()
    if not row: con.close(); raise HTTPException(404,"User not found")
    con.execute("UPDATE users SET verified=? WHERE id=?",(1 if approved else 0,user_id))
    con.execute("UPDATE businesses SET verification_status=? WHERE user_id=?",("verified" if approved else "rejected",user_id))
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",(u["id"],"business_verification","user",user_id,int(time.time())))
    con.commit(); con.close(); return {"user_id":user_id,"verified":approved}
@app.get("/api/admin/listings")
def admin_listings(u=Depends(admin)):
    con=db(); rows=[dict(r) for r in con.execute("SELECT l.*,u.email FROM listings l JOIN users u ON u.id=l.seller_id ORDER BY l.created_at DESC")]; con.close(); return rows
@app.get("/api/admin/master-data/export")
def export_master_data(dataset:str=Query(...),u=Depends(admin)):
    allowed={
        "sectors":"SELECT code,name,industry_group FROM sectors ORDER BY code",
        "categories":"SELECT id,name,sector_code FROM categories ORDER BY sector_code,id",
        "activities":"SELECT id,name,category_id,status,notes FROM activities ORDER BY category_id,id",
        "provinces":"SELECT name FROM provinces ORDER BY name",
    }
    if dataset not in allowed: raise HTTPException(400,"Unknown export dataset")
    import csv,io
    con=db(); cursor=con.execute(allowed[dataset]); columns=[description[0] for description in cursor.description]
    rows=cursor.fetchall(); con.close()
    output=io.StringIO(newline="")
    writer=csv.writer(output); writer.writerow(columns); writer.writerows(rows)
    output.seek(0)
    headers={"Content-Disposition":f"attachment; filename={dataset}.csv"}
    return StreamingResponse(iter([output.getvalue()]),media_type="text/csv",headers=headers)
@app.patch("/api/admin/listings/{listing_id}/status")
def listing_status(listing_id:int,status:str,u=Depends(admin)):
    if status not in ("active","rejected","suspended"): raise HTTPException(400,"Invalid status")
    con=db(); cur=con.execute("UPDATE listings SET status=? WHERE id=?",(status,listing_id))
    if cur.rowcount==0: con.close(); raise HTTPException(404,"Listing not found")
    con.execute("INSERT INTO audit_log(actor_id,action,object_type,object_id,created_at) VALUES(?,?,?,?,?)",(u["id"],"listing_status:"+status,"listing",listing_id,int(time.time())))
    con.commit(); con.close(); return {"listing_id":listing_id,"status":status}
