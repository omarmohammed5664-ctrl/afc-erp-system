import streamlit as st
import pandas as pd
from supabase import create_client, Client
import os

# --- 1. الإعدادات والاتصال ---
url = "https://ujlajbefkqgpspjayufx.supabase.co"
key = "sb_publishable_an2GXAzbICDHHZdX3TVGFQ_BsC4IWPH"
supabase: Client = create_client(url, key)

st.set_page_config(page_title="نظام AFC Cloud ERP", layout="wide")

# --- تحديد مسار الصورة التلقائي ---
current_dir = os.path.dirname(__file__)
logo_path = os.path.join(current_dir, "logo.png")

# دوال جلب البيانات
def login_user(username, password):
    try:
        res = supabase.table('users').select("*").eq("username", username).eq("password", password).execute()
        return res.data[0] if res.data else None
    except: return None

def get_inventory():
    try:
        res = supabase.table('item').select("*").execute()
        return res.data if res.data else []
    except: return []

def get_sales_history():
    try:
        res = supabase.table('sales_history').select("*").order('created_at', desc=True).execute()
        return res.data if res.data else []
    except: return []

# --- 2. إدارة الجلسة ---
if 'logged_in' not in st.session_state:
    st.session_state.update({'logged_in': False, 'user': None, 'user_name': None})

# --- 3. شاشة تسجيل الدخول ---
if not st.session_state['logged_in']:
    st.title("🔐 تسجيل الدخول - نظام AFC")
    u_in = st.text_input("اسم المستخدم")
    p_in = st.text_input("كلمة المرور", type="password")
    
    if st.button("دخول"):
        user_data = login_user(u_in, p_in)
        if user_data:
            st.session_state.update({'logged_in': True, 'user': user_data, 'user_name': str(user_data['username'])})
            st.rerun()
        elif u_in == "admin" and p_in == "1234":
            st.session_state.update({
                'logged_in': True, 'user_name': "admin",
                'user': {"username": "admin", "is_admin": True, "can_sell": True, 
                         "can_view_inventory": True, "can_manage_stock": True, "can_view_reports": True}
            })
            st.rerun()
        else: st.error("❌ بيانات الدخول خاطئة")
else:
    curr_user = st.session_state['user']
    
    # --- الشريط الجانبي (Sidebar) والشعار ---
    with st.sidebar:
        if os.path.exists(logo_path):
            st.image(logo_path, use_container_width=True)
        else:
            st.markdown("<h1 style='text-align: center; color: #FF4B4B;'>AFC ERP</h1>", unsafe_allow_html=True)
            st.caption("تنبيه: ضع ملف logo.png في مجلد الكود لتظهر الصورة")
        
        st.divider()
        st.markdown(f"<h3 style='text-align: center;'>👤 {st.session_state['user_name']}</h3>", unsafe_allow_html=True)
        st.divider()

        # القائمة الرئيسية بناءً على الصلاحيات الكاملة
        options = []
        if curr_user.get('can_sell'): options.append("🍎 شاشة البيع")
        if curr_user.get('can_view_inventory'): options.append("📦 جرد المستودع")
        if curr_user.get('can_manage_stock'): options.append("🔃 حركة المخزن")
        if curr_user.get('can_view_reports'): options.append("⚙️ الإدارة والتقارير")
        if curr_user.get('is_admin'): options.append("👥 إدارة المستخدمين")
        options.append("🛠️ إعدادات الحساب")

        menu = st.sidebar.radio("القائمة الرئيسية:", options)
        if st.sidebar.button("تسجيل الخروج"):
            st.session_state.clear()
            st.rerun()

    # --- 4. شاشات النظام ---

    if menu == "🍎 شاشة البيع":
        st.header("🛒 نقطة البيع")
        inv = get_inventory()
        if inv:
            items_dict = {f"{i['name']}": i for i in inv}
            sel = st.selectbox("اختر الصنف", list(items_dict.keys()))
            item = items_dict[sel]
            qty = st.number_input("الكمية", min_value=1, step=1, value=1)
            total = qty * item.get('price', 0)
            st.warning(f"💵 المبلغ المطلوب: {total} دينار")
            
            if st.button("إتمام عملية البيع"):
                if item.get('quantity', 0) >= qty:
                    new_q = int(item['quantity']) - int(qty)
                    supabase.table('item').update({"quantity": new_q}).eq("name", item['name']).execute()
                    try:
                        supabase.table('sales_history').insert({
                            "item_name": item['name'], "quantity": int(qty), 
                            "total_price": int(total), "created_by": st.session_state['user_name']
                        }).execute()
                        st.success("✅ تمت العملية بنجاح")
                        st.rerun()
                    except Exception as e: st.error(f"خطأ في الحفظ: {e}")
                else: st.error("❌ الكمية غير كافية")

    elif menu == "📦 جرد المستودع":
        st.header("📋 جرد المخزون الحالي")
        inv = get_inventory()
        if inv:
            df = pd.DataFrame(inv)
            st.dataframe(df, use_container_width=True)
        else: st.info("المستودع فارغ حالياً.")

    elif menu == "🔃 حركة المخزن":
        st.header("🔃 حركة الصادر والوارد")
        data = get_inventory()
        if data:
            c1, c2 = st.columns(2)
            with c1:
                st.subheader("📥 وارد")
                s_in = st.selectbox("الصنف الوارد", [i['name'] for i in data], key="in")
                q_in = st.number_input("الكمية المضافة", min_value=1)
                if st.button("حفظ الوارد"):
                    curr = next(i for i in data if i['name'] == s_in)
                    supabase.table('item').update({"quantity": int(curr['quantity']) + int(q_in)}).eq("name", s_in).execute()
                    st.rerun()
            with c2:
                st.subheader("📤 صادر")
                s_out = st.selectbox("الصنف الصادر", [i['name'] for i in data], key="out")
                q_out = st.number_input("الكمية المخصومة", min_value=1)
                if st.button("حفظ الصادر"):
                    curr = next(i for i in data if i['name'] == s_out)
                    if curr['quantity'] >= q_out:
                        supabase.table('item').update({"quantity": int(curr['quantity']) - int(q_out)}).eq("name", s_out).execute()
                        st.rerun()

    elif menu == "⚙️ الإدارة والتقارير":
        st.header("📊 التقارير الرقابية والمالية")
        t1, t2, t3 = st.tabs(["➕ إضافة أصناف", "📝 تعديل الأسعار", "📄 سجل المبيعات"])
        with t1:
            with st.form("add_item"):
                i_id = st.text_input("ID المادة")
                i_n = st.text_input("اسم المادة")
                i_q = st.number_input("الكمية الأولية", step=1)
                i_p = st.number_input("سعر البيع", step=1)
                if st.form_submit_button("إضافة للمخزن"):
                    supabase.table('item').insert({"item_id": i_id, "name": i_n, "quantity": int(i_q), "price": int(i_p)}).execute()
                    st.rerun()
        with t2:
            data = get_inventory()
            if data:
                e_n = st.selectbox("اختر المادة للتعديل", [i['name'] for i in data])
                curr = next(i for i in data if i['name'] == e_n)
                n_p = st.number_input("سعر جديد", value=int(curr.get('price', 0)))
                if st.button("تحديث السعر"):
                    supabase.table('item').update({"price": int(n_p)}).eq("name", e_n).execute()
                    st.rerun()
        with t3:
            s = get_sales_history()
            if s:
                df = pd.DataFrame(s)
                cols = ['created_at', 'item_name', 'quantity', 'total_price', 'created_by']
                df = df[[c for c in cols if c in df.columns]]
                st.dataframe(df, use_container_width=True)
                st.metric("إجمالي المبيعات", f"{sum(i['total_price'] for i in s)} دينار")

    elif menu == "👥 إدارة المستخدمين":
        st.header("👥 صلاحيات الموظفين")
        with st.expander("➕ إضافة موظف جديد"):
            with st.form("new_user"):
                un = st.text_input("اسم المستخدم")
                up = st.text_input("كلمة السر")
                c_a = st.checkbox("مدير نظام")
                if st.form_submit_button("حفظ الموظف"):
                    supabase.table('users').insert({
                        "username": un, "password": up, "can_sell": True, "is_admin": c_a, 
                        "can_view_inventory": True, "can_manage_stock": True, "can_view_reports": True
                    }).execute()
                    st.rerun()
        users = supabase.table('users').select("*").execute().data
        if users:
            for u in users:
                c1, c2 = st.columns([4, 1])
                c1.write(f"👤 {u['username']} {'(مدير)' if u['is_admin'] else ''}")
                if u['username'] != st.session_state['user_name']:
                    if c2.button(f"حذف", key=u['username']):
                        supabase.table('users').delete().eq("username", u['username']).execute()
                        st.rerun()

    elif menu == "🛠️ إعدادات الحساب":
        st.header("🛠️ تحديث بياناتي")
        with st.form("update_me"):
            new_u = st.text_input("الاسم الجديد", value=st.session_state['user_name'])
            new_p = st.text_input("كلمة مرور جديدة", type="password")
            if st.form_submit_button("حفظ التعديلات"):
                supabase.table('users').update({"username": new_u, "password": new_p}).eq("username", st.session_state['user_name']).execute()
                st.session_state.clear()
                st.rerun()