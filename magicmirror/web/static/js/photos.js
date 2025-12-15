// Photos 页面主要 JavaScript 逻辑

// 全局变量
let allPhotos = [];
let currentPage = 1;
const itemsPerPage = 8;

// 情绪颜色映射 (冷暖色调配置)
const emotionConfig = {
    'happy': { color: '#ff6b6b', label: '开心' },     // 暖红
    'surprise': { color: '#feca57', label: '惊讶' },     // 暖黄
    'neutral': { color: '#8395a7', label: '平静' },     // 中性灰蓝
    'sad': { color: '#54a0ff', label: '伤心' },     // 冷蓝
    'angry': { color: '#ee5253', label: '生气' },     // 激进红
    'fear': { color: '#5f27cd', label: '害怕' },     // 冷紫
    'disgust': { color: '#1dd1a1', label: '厌恶' }      // 冷绿
};

function getEmotionStyle(emotion) {
    // 默认配置
    const config = emotionConfig[emotion] || { color: '#c8d6e5', label: emotion };
    return config;
}

function formatDate(isoString) {
    const date = new Date(isoString);
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, '0');
    const d = String(date.getDate()).padStart(2, '0');
    const hh = String(date.getHours()).padStart(2, '0');
    const mm = String(date.getMinutes()).padStart(2, '0');
    const ss = String(date.getSeconds()).padStart(2, '0');
    return `${y}-${m}-${d} ${hh}:${mm}:${ss}`;
}

async function loadPhotos() {
    try {
        // 获取所有照片数据 (实际项目中如果数据量大，建议后端分页)
        // 这里假设一次获取最近的 100 张
        const response = await fetch('/api/photos/recent?limit=100');
        const data = await response.json();

        if (data.photos && data.photos.length > 0) {
            allPhotos = data.photos;
            currentPage = 1;
            renderPage();
        } else {
            document.getElementById('photo-grid').innerHTML = `
                <div class="col-12 text-center py-5">
                    <i class="bi bi-images" style="font-size: 3rem; color: #ddd;"></i>
                    <p class="text-muted mt-3">相册是空的，快去拍一张吧！</p>
                </div>
            `;
            document.getElementById('pagination-controls').style.display = 'none';
        }
    } catch (error) {
        console.error(error);
        document.getElementById('photo-grid').innerHTML = '<p class="text-center text-danger">加载失败，请检查服务状态</p>';
    }
}

function renderPage() {
    const grid = document.getElementById('photo-grid');
    grid.innerHTML = '';

    // 计算分页切片
    const start = (currentPage - 1) * itemsPerPage;
    const end = start + itemsPerPage;
    const pagePhotos = allPhotos.slice(start, end);
    const totalPages = Math.ceil(allPhotos.length / itemsPerPage);

    pagePhotos.forEach(photo => {
        const col = document.createElement('div');
        col.className = 'col-xl-3 col-lg-4 col-md-6 col-sm-12'; // 响应式布局调整

        const timeStr = formatDate(photo.timestamp);
        const emoStyle = getEmotionStyle(photo.emotion);

        // 重要：这里假设后端有一个接口可以直接访问图片文件
        // 如果文件名是 timestamp_emotion.jpg，路径可能是 /api/photos/file/xxx
        // 或者直接用静态文件路径
        const imgSrc = `/api/photos/file/${photo.filename}`;

        col.innerHTML = `
            <div class="photo-card" onclick="openPreview('${imgSrc}', '${timeStr}', '${photo.emotion}')">
                <div class="photo-img-wrapper">
                    <img src="${imgSrc}" class="photo-img"
                         onerror="this.src='https://placehold.co/400x300?text=Image+Lost'">
                </div>
                <div class="photo-meta-time">
                    ${timeStr}
                </div>
                <div class="emotion-badge" style="background-color: ${emoStyle.color}">
                    ${emoStyle.label}
                </div>
            </div>
        `;
        grid.appendChild(col);
    });

    // 更新分页控件状态
    document.getElementById('pagination-controls').style.setProperty('display', 'flex', 'important');
    document.getElementById('page-info').innerText = `第 ${currentPage} / ${totalPages} 页`;
    document.getElementById('prev-btn').disabled = currentPage === 1;
    document.getElementById('next-btn').disabled = currentPage === totalPages;
}

function changePage(delta) {
    currentPage += delta;
    renderPage();
    // 滚动到顶部
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// 打开预览窗口
const previewModal = new bootstrap.Modal(document.getElementById('previewModal'));

window.openPreview = function (src, time, emotion) {
    const img = document.getElementById('modal-img');
    const timeSpan = document.getElementById('modal-time');
    const badge = document.getElementById('modal-badge');

    img.src = src;
    timeSpan.innerText = time;

    const style = getEmotionStyle(emotion);
    badge.innerText = style.label;
    badge.style.backgroundColor = style.color;

    previewModal.show();
}

async function capturePhoto() {
    const btn = document.querySelector('.fab-camera');
    const originalHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-grow spinner-grow-sm"></span>';
    btn.disabled = true;

    try {
        // 假设拍照接口返回新的照片数据
        const res = await fetch('/api/photos/capture', { method: 'POST' });
        const data = await res.json();

        if (data.status === 'success' || data.photo_id) {
            // 重新加载列表，会包含新照片（通常排在最前）
            await loadPhotos();

            // 自动打开新拍照片的预览
            // (这一步可选，如果不需要自动弹窗可以注释掉)
            // const newPhoto = allPhotos[0];
            // if(newPhoto) openPreview(..., ..., ...);
        } else {
            alert('拍照失败: ' + (data.message || '未知错误'));
        }
    } catch (e) {
        console.error(e);
        alert('相机连接失败，请检查服务');
    } finally {
        btn.innerHTML = originalHtml;
        btn.disabled = false;
    }
}

document.addEventListener('DOMContentLoaded', loadPhotos);
