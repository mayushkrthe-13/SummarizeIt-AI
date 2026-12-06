import os
import streamlit as st

from modules.auth import (
    MAX_HISTORY_ITEMS,
    add_to_user_history,
    authenticate_user,
    clear_all_history,
    delete_selected_history,
    get_user_history,
    load_data,
    logout_user,
    register_user,
)
from modules.exporter import create_word_doc, render_copy_button
from modules.pdf_engine import (
    answer_question_from_pdf,
    extract_text_from_pdf,
    summarize_text,
)
from modules.styles import apply_custom_styles, render_top_banner

st.set_page_config(page_title="SummarizeIt AI", layout="centered")
apply_custom_styles()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "is_guest" not in st.session_state:
    st.session_state.is_guest = False
if "active_page" not in st.session_state:
    st.session_state.active_page = "Summarizer"
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "show_qa_box" not in st.session_state:
    st.session_state.show_qa_box = False
if "qa_answer" not in st.session_state:
    st.session_state.qa_answer = None


def render_auth_screen():
    render_top_banner("WELCOME to SummarizeIt AI", subtitle_text=None, is_login=True)

    _, center_col, _ = st.columns([0.12, 0.76, 0.12])
    with center_col:
        tab_login, tab_signup = st.tabs(["🔐 Sign In", "✨ Sign Up"])

        with tab_login:
            with st.form("login_form"):
                login_user = st.text_input("Username")
                login_pass = st.text_input("Password", type="password")
                submitted_login = st.form_submit_button("Sign In", type="primary", use_container_width=True)

                if submitted_login:
                    ok, msg = authenticate_user(login_user, login_pass)
                    if ok:
                        st.session_state.logged_in = True
                        st.session_state.is_guest = False
                        st.session_state.current_user = login_user.strip()
                        st.session_state.active_page = "Summarizer"
                        st.session_state.last_result = None
                        st.session_state.show_qa_box = False
                        st.session_state.qa_answer = None
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with tab_signup:
            with st.form("signup_form"):
                new_user = st.text_input("Choose a Username")
                new_pass = st.text_input("Choose a Password", type="password")
                confirm_pass = st.text_input("Confirm Password", type="password")
                submitted_signup = st.form_submit_button("Create Account", type="primary", use_container_width=True)

                if submitted_signup:
                    if new_pass != confirm_pass:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = register_user(new_user, new_pass)
                        if ok:
                            st.session_state.logged_in = True
                            st.session_state.is_guest = False
                            st.session_state.current_user = new_user.strip()
                            st.session_state.active_page = "Summarizer"
                            st.session_state.last_result = None
                            st.session_state.show_qa_box = False
                            st.session_state.qa_answer = None
                            st.success("Account created and signed in!")
                            st.rerun()
                        else:
                            st.error(msg)

        st.divider()
        if st.button("🚀 Skip & Continue as Guest", use_container_width=True):
            st.session_state.logged_in = True
            st.session_state.is_guest = True
            st.session_state.current_user = "Guest"
            st.session_state.active_page = "Summarizer"
            st.session_state.last_result = None
            st.session_state.show_qa_box = False
            st.session_state.qa_answer = None
            st.rerun()


def render_summarizer_page(user_api_key: str):
    render_top_banner(
        "SummarizeIt AI: AI PDF Summarizer",
        subtitle_text="Smart PDF Summarizer — Sign in to save up to 10 summaries or continue as a guest",
        is_login=False,
    )

    summary_style = st.sidebar.selectbox(
        "Summary Format",
        ["Bullet Points", "Short Paragraph", "Key Takeaways & Study Notes"],
    )
    summary_length = st.sidebar.selectbox(
        "Summary Length",
        ["Short", "Medium", "Detailed"],
        index=1,
    )

    upload_col, qa_btn_col = st.columns([0.72, 0.28], vertical_alignment="center")
    with upload_col:
        uploaded_file = st.file_uploader("Upload your PDF document", type=["pdf"])
    with qa_btn_col:
        if st.button("❓ Ask Questions", use_container_width=True):
            st.session_state.show_qa_box = not st.session_state.show_qa_box

    if st.session_state.show_qa_box:
        with st.container(border=True):
            st.subheader("❓ Ask Questions About Your PDF")
            question_text = st.text_input(
                "Type your question from the uploaded PDF:",
                placeholder="Example: What are the main conclusions in this document?",
            )
            if st.button("Get Answer", type="primary", key="ask_pdf_question_btn"):
                st.session_state.show_qa_box = True
                if not user_api_key:
                    st.error("Please enter your Gemini API key in the sidebar.")
                elif not uploaded_file:
                    st.warning("Please upload a PDF file first.")
                elif not question_text.strip():
                    st.warning("Please enter a question first.")
                else:
                    with st.spinner("Finding answer from PDF..."):
                        try:
                            pdf_text, _ = extract_text_from_pdf(uploaded_file)
                            if not pdf_text.strip():
                                st.error("No text found. PDF might be an image or scan.")
                            else:
                                ans, ans_model = answer_question_from_pdf(
                                    pdf_text, question_text.strip(), user_api_key
                                )
                                st.session_state.qa_answer = (question_text.strip(), ans, ans_model)
                        except Exception as e:
                            st.error(f"Error: {e}")

            if st.session_state.qa_answer:
                q_asked, q_ans, q_model = st.session_state.qa_answer
                st.markdown(f"**Question:** {q_asked}")
                st.caption(f"Answered using: `{q_model}`")
                st.write(q_ans)

    if uploaded_file is not None:
        preview_text, page_count = extract_text_from_pdf(uploaded_file)
        word_count = len(preview_text.split())
        col1, col2 = st.columns(2)
        col1.metric("Pages", page_count)
        col2.metric("Extracted Words", word_count)

    _, btn_col, _ = st.columns([0.25, 0.5, 0.25])
    with btn_col:
        summarize_clicked = st.button("✨ Summarize PDF", type="primary", use_container_width=True)

    if summarize_clicked:
        if not user_api_key:
            st.error("Please enter your Gemini API key in the sidebar.")
        elif not uploaded_file:
            st.warning("Please upload a PDF file first.")
        else:
            with st.spinner("Processing document..."):
                try:
                    text, _ = extract_text_from_pdf(uploaded_file)
                    if not text.strip():
                        st.error("No text found. PDF might be an image or scan.")
                    else:
                        summary, used_model = summarize_text(
                            text,
                            user_api_key,
                            style=summary_style,
                            length=summary_length,
                        )
                        base_name = uploaded_file.name.rsplit(".", 1)[0]

                        if not st.session_state.is_guest and st.session_state.current_user:
                            add_to_user_history(
                                username=st.session_state.current_user,
                                pdf_name=uploaded_file.name,
                                style=summary_style,
                                length=summary_length,
                                model_used=used_model,
                                summary_text=summary,
                            )

                        st.session_state.last_result = {
                            "base_name": base_name,
                            "used_model": used_model,
                            "summary": summary,
                        }
                except Exception as e:
                    st.error(f"Error: {e}")

    result = st.session_state.last_result
    if result:
        st.success(f"Generated using: `{result['used_model']}`")
        st.subheader("📌 Summary")
        st.write(result["summary"])

        docx_data = create_word_doc(
            result["summary"],
            title=f"{result['base_name']} - Summary",
            watermark_text="Generated by SummarizeIt AI",
        )

        dl_col, copy_col = st.columns([0.65, 0.35], vertical_alignment="center")
        with dl_col:
            st.download_button(
                label="⬇️ Download Summary (.docx)",
                data=docx_data,
                file_name=f"{result['base_name']}_summary.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with copy_col:
            render_copy_button(result["summary"], button_label="📋 Copy Summary")


def render_history_page():
    render_top_banner("SummarizeIt AI: AI PDF Summarizer", subtitle_text=None, is_login=False)
    st.subheader("🕒 Summary History")

    _, center_col, _ = st.columns([0.08, 0.84, 0.08])
    with center_col:
        if st.session_state.is_guest or not st.session_state.current_user:
            st.info(
                "You are currently in Guest mode. Sign in or create an account to save and view your last 10 PDF summaries."
            )
            return

        history_items = get_user_history(st.session_state.current_user)
        st.caption(f"Showing up to your last {MAX_HISTORY_ITEMS} summaries for **{st.session_state.current_user}**.")

        if not history_items:
            st.warning("No summaries saved yet. Summarize a PDF on the Summarizer page to build your history.")
            return

        for idx, item in enumerate(history_items, start=1):
            length_label = item.get("length", "Medium")
            header_label = f"{idx}. {item['pdf_name']} — {item['timestamp']} ({item['style']}, {length_label})"
            with st.expander(header_label, expanded=(idx == 1)):
                st.caption(f"Model used: `{item['model_used']}`")
                st.write(item["summary"])

                clean_base = item["pdf_name"].rsplit(".", 1)[0]
                docx_bytes = create_word_doc(
                    item["summary"],
                    title=f"{clean_base} - Summary",
                    watermark_text="Generated by SummarizeIt AI",
                )
                st.download_button(
                    label="⬇️ Download This Summary (.docx)",
                    data=docx_bytes,
                    file_name=f"{clean_base}_summary.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key=f"history_download_{idx}",
                )

        st.divider()
        st.subheader("🗑️ Clear / Delete History")

        option_labels = [
            f"{i + 1}. {entry['pdf_name']} ({entry['timestamp']})"
            for i, entry in enumerate(history_items)
        ]
        selected_labels = st.multiselect(
            "Select specific summaries to delete:",
            options=option_labels,
            placeholder="Choose one or more items...",
        )

        del_sel_col, clear_all_col = st.columns(2)
        with del_sel_col:
            if st.button("Delete Selected", use_container_width=True):
                if not selected_labels:
                    st.warning("Please select at least one item to delete.")
                else:
                    indices_to_remove = [option_labels.index(lbl) for lbl in selected_labels]
                    delete_selected_history(st.session_state.current_user, indices_to_remove)
                    st.success("Selected history items deleted.")
                    st.rerun()

        with clear_all_col:
            if st.button("Clear All History", type="primary", use_container_width=True):
                clear_all_history(st.session_state.current_user)
                st.success("All saved history cleared.")
                st.rerun()


def render_profile_page():
    render_top_banner("SummarizeIt AI: AI PDF Summarizer", subtitle_text=None, is_login=False)
    st.subheader("👤 Profile & Account")

    current_user = st.session_state.current_user or "Guest"
    c1, c2 = st.columns(2)
    c1.metric("Current Mode", "Guest" if st.session_state.is_guest else "Account")
    c2.metric("Active User", current_user)

    if not st.session_state.is_guest:
        saved_count = len(get_user_history(current_user))
        st.caption(f"Saved Summaries: **{saved_count} / {MAX_HISTORY_ITEMS}**")

    st.divider()
    st.subheader("🔄 Switch Account")

    data = load_data()
    all_usernames = list(data.get("users", {}).keys())

    if all_usernames:
        with st.form("switch_account_form"):
            target_user = st.selectbox("Select Saved Account", all_usernames)
            target_password = st.text_input("Enter Password for Selected Account", type="password")
            switch_clicked = st.form_submit_button("Switch to Selected Account", type="primary", use_container_width=True)

            if switch_clicked:
                ok, msg = authenticate_user(target_user, target_password)
                if ok:
                    st.session_state.logged_in = True
                    st.session_state.is_guest = False
                    st.session_state.current_user = target_user
                    st.session_state.last_result = None
                    st.session_state.active_page = "Summarizer"
                    st.session_state.show_qa_box = False
                    st.session_state.qa_answer = None
                    st.success(f"Switched to {target_user}.")
                    st.rerun()
                else:
                    st.error(msg)
    else:
        st.info("No other saved accounts found yet.")

    st.divider()
    _, out_col, _ = st.columns([0.2, 0.6, 0.2])
    with out_col:
        if st.button("🚪 Log Out / Go to Login Screen", key="profile_logout_btn", use_container_width=True):
            logout_user()
            st.rerun()


if not st.session_state.logged_in:
    render_auth_screen()
else:
    st.sidebar.header("⚙️ Setup")
    default_key = os.getenv("GEMINI_API_KEY", "")
    user_api_key = st.sidebar.text_input(
        "Paste Gemini API Key Here:",
        value=default_key,
        type="password",
        help="Or set the GEMINI_API_KEY environment variable before running Streamlit.",
    )

    st.sidebar.divider()
    st.sidebar.markdown(f"**Active User:** `{st.session_state.current_user}`")
    st.sidebar.markdown(f"**Current View:** `{st.session_state.active_page}`")

    if st.sidebar.button("📄 Summarizer", key="nav_summarizer"):
        st.session_state.active_page = "Summarizer"
        st.rerun()

    if st.sidebar.button("🕒 History", key="nav_history"):
        st.session_state.active_page = "History"
        st.rerun()

    if st.sidebar.button("👤 Profile", key="nav_profile"):
        st.session_state.active_page = "Profile"
        st.rerun()

    st.sidebar.divider()
    if st.sidebar.button("🚪 Log Out / Go to Login Screen", key="sidebar_logout_btn"):
        logout_user()
        st.rerun()

    if st.session_state.active_page == "History":
        render_history_page()
    elif st.session_state.active_page == "Profile":
        render_profile_page()
    else:
        render_summarizer_page(user_api_key)