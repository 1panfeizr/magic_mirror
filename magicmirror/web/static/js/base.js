// Base 全局 JavaScript 逻辑

// 全局 Tooltip 实例缓存
let sensorTooltip = null;
let aiTooltip = null;

// 生成 Tooltip 的 HTML 内容
function generateTooltipHtml(items) {
    let html = '<div style="padding:5px 0;">';
    items.forEach(item => {
        const dotClass = item.status === 'online' ? 'online' : 'error';
        const statusText = item.status === 'online' ? '运行中' : '异常/离线';
        const color = item.status === 'online' ? '#2ecc71' : '#e74c3c';

        html += `
        <div style="display:flex; align-items:center; margin-bottom:5px; justify-content:space-between;">
            <div style="display:flex; align-items:center;">
                <span class="status-dot ${dotClass}"></span>
                <span>${item.name}</span>
            </div>
            <span style="font-size:0.8em; color:${color}; margin-left:15px;">${statusText}</span>
        </div>
    `;
    });
    html += '</div>';
    return html;
}

async function checkSystemStatus() {
    try {
        const response = await fetch('/api/system/status');
        const data = await response.json();

        // --- 1. 处理传感器 ---
        const sensors = data.sensors || [];
        const sensorTotal = sensors.length;
        const sensorOnline = sensors.filter(s => s.status === 'online').length;

        // 更新计数
        const sensorBadge = document.getElementById('sensor-count');
        sensorBadge.innerText = `${sensorOnline}/${sensorTotal}`;
        sensorBadge.className = `badge rounded-pill ${sensorOnline === sensorTotal ? 'bg-success' : 'bg-warning'}`;

        // 更新 Tooltip 内容
        const sensorRow = document.getElementById('sensor-row');
        // 销毁旧实例 (必须这样做才能更新内容)
        if (sensorTooltip) sensorTooltip.dispose();
        // 设置新 Title 属性
        sensorRow.setAttribute('data-bs-title', generateTooltipHtml(sensors));
        // 重新初始化
        sensorTooltip = new bootstrap.Tooltip(sensorRow, { customClass: 'custom-tooltip' });


        // --- 2. 处理 AI 引擎 ---
        const ais = data.ai || [];
        const aiTotal = ais.length;
        const aiOnline = ais.filter(a => a.status === 'online').length;

        // 更新计数
        const aiBadge = document.getElementById('ai-count');
        aiBadge.innerText = `${aiOnline}/${aiTotal}`;
        aiBadge.className = `badge rounded-pill ${aiOnline === aiTotal ? 'bg-success' : 'bg-warning'}`;

        // 更新 Tooltip 内容
        const aiRow = document.getElementById('ai-row');
        if (aiTooltip) aiTooltip.dispose();
        aiRow.setAttribute('data-bs-title', generateTooltipHtml(ais));
        aiTooltip = new bootstrap.Tooltip(aiRow, { customClass: 'custom-tooltip' });

    } catch (e) {
        console.log('Status check failed', e);
    }
}

// 页面加载后立即检查，并每 10 秒刷新一次状态
document.addEventListener('DOMContentLoaded', () => {
    checkSystemStatus();
    setInterval(checkSystemStatus, 10000);
});
