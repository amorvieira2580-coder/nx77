import streamlit as st
import os
import yt_dlp
import subprocess
import math
import json
import zipfile

OUTPUT_FOLDER = "cortes_tiktok"
INPUT_FILE_TEMPLATE = "original_{}.mp4"

# === CONFIGURAÇÃO DE PÁGINA ===
st.set_page_config(
    page_title="App de Cortes YouTube",
    page_icon="🎬",
    layout="centered"
)

# === ESTILO: FUNDO PERSONALIZADO ===
st.markdown(
    """
    <style>
    .stApp {
        background: url("fundo.png") no-repeat center center fixed;
        background-size: cover;
        color: #f5f5f5;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #ff2e63 !important;
        text-shadow: 2px 2px 4px #000;
    }
    .stButton>button, .stTextArea textarea, .stNumberInput input, .stDownloadButton>button, .stCheckbox label, .stSelectbox label, .stRadio label {
        background: rgba(30, 30, 30, 0.55) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        color: #f5f5f5 !important;
        border: 1px solid rgba(255,255,255,0.2) !important;
        border-radius: 12px !important;
    }
    .stButton>button:hover, .stDownloadButton>button:hover {
        background: rgba(255, 46, 99, 0.7) !important;
        color: #fff !important;
        border: 1px solid rgba(255,255,255,0.4) !important;
    }
    .stSuccess {
        background-color: rgba(30, 70, 30, 0.55) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        color: #d4ffd4 !important;
        border-radius: 8px;
        padding: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# === CABEÇALHO COM LOGO ===
st.markdown("<div style='text-align: center; padding: 30px; background-color: rgba(0,0,0,0);'>", unsafe_allow_html=True)

st.image("logo.png", width=400)

st.markdown(
    """
    <h1 style="color: #ff2e63;">🎬 App de Cortes para YouTube → TikTok/Reels</h1>
    <p style="color: #f5f5f5;">Transforme vídeos do YouTube em cortes prontos para redes sociais</p>
    </div>
    """,
    unsafe_allow_html=True
)

# === BAIXAR VÍDEO COM yt-dlp ===
def download_video(url, output_file, incluir_audio):
    if incluir_audio:
        ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': output_file,
            'merge_output_format': 'mp4'
        }
    else:
        ydl_opts = {
            'format': 'bestvideo',
            'outtmpl': output_file,
            'merge_output_format': 'mp4'
        }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        duration = info.get("duration", 0)
    return duration

# === PEGAR RESOLUÇÃO ORIGINAL ===
def get_video_resolution(file_path):
    command = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=width,height",
        "-of", "json", file_path
    ]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    info = json.loads(result.stdout)
    if "streams" in info and len(info["streams"]) > 0:
        width = info["streams"][0]["width"]
        height = info["streams"][0]["height"]
        return width, height
    return None, None

# === PROCESSAR VÍDEO COM DIFERENTES FORMATOS ===
def process_video_crop(input_file, output_file, start, duration, plataforma, incluir_audio):
    if plataforma == "3:4 (Padrão )":
        vf_filter = "crop=ih*3/4:ih:(iw-ih*3/4)/2:0,scale=1080:1440"
    elif plataforma == "YouTube (16:9)":
        vf_filter = "scale=1920:1080"
    elif plataforma == "TikTok (9:16)":
        vf_filter = "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920"
    elif plataforma == "Instagram Reels (9:16)":
        vf_filter = "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920"
    else:
        vf_filter = "scale=1080:1440"  # fallback

    if incluir_audio:
        audio_args = ["-c:a", "aac", "-b:a", "128k", "-ar", "48000"]
    else:
        audio_args = ["-an"]  # remove audio

    command = [
        "ffmpeg", "-ss", str(start), "-i", input_file, "-t", str(duration),
        "-vf", vf_filter, "-r", "60",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
        *audio_args,
        "-y", output_file
    ]
    subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

# === CRIAR ZIP DOS CORTES ===
def criar_zip(pasta, zip_name="cortes.zip"):
    zip_path = os.path.join(pasta, zip_name)
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for root, dirs, files in os.walk(pasta):
            for file in files:
                if file.endswith(".mp4"):
                    zipf.write(os.path.join(root, file), file)
    return zip_path

# === INTERFACE STREAMLIT ===
urls_input = st.text_area("Cole os links do YouTube (um por linha):")
corte_duracao = st.number_input("Duração de cada corte (segundos):", min_value=5, max_value=120, value=15, step=5)
apagar_original = st.checkbox("🗑️ Apagar vídeo original após gerar cortes", value=True)
plataforma = st.selectbox(
    "Escolha o formato dos cortes:",
    ["3:4 (Padrão )", "YouTube (16:9)", "TikTok (9:16)", "Instagram Reels (9:16)"]
)
incluir_audio = st.radio("Incluir áudio nos cortes?", ["Sim", "Não"], index=0)

if st.button("Processar vídeos"):
    urls = [u.strip() for u in urls_input.split("\n") if u.strip()]
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    for url in urls:
        st.write(f"🔗 Processando vídeo: {url}")

        video_name = url.split("=")[-1]
        input_file = INPUT_FILE_TEMPLATE.format(video_name)

        if not os.path.exists(input_file):
            st.write("⬇️ Baixando vídeo...")
            video_duration = download_video(url, input_file, incluir_audio == "Sim")
        else:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", input_file],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            video_duration = float(result.stdout.strip())

        width, height = get_video_resolution(input_file)
        st.write(f"📐 Resolução detectada: {width}x{height}")

        num_cortes = math.ceil(video_duration / corte_duracao)
        st.write(f"🎬 O vídeo tem {video_duration:.2f}s → será dividido em {num_cortes} cortes de {corte_duracao}s.")

        for i in range(num_cortes):
            start = i * corte_duracao
            duracao_corte = min(corte_duracao, video_duration - start)
            output_file = os.path.join(OUTPUT_FOLDER, f"corte_{video_name}_{i+1:03d}.mp4")

            process_video_crop(input_file, output_file, start, duracao_corte, plataforma, incluir_audio == "Sim")

        st.success(f"✅ {num_cortes} cortes gerados para o vídeo: {url}")

        # === APAGAR VÍDEO ORIGINAL SE OPÇÃO ESTIVER MARCADA ===
        if apagar_original and os.path.exists(input_file):
            os.remove(input_file)
            st.info(f"🗑️ Vídeo original removido: {input_file}")

    # Criar ZIP após processar todos os vídeos
    zip_path = criar_zip(OUTPUT_FOLDER)
    with open(zip_path, "rb") as f:
        st.download_button(
            label="📥 Baixar todos os cortes em ZIP",
            data=f,
            file_name="cortes.zip",
            mime="application/zip"
        )
