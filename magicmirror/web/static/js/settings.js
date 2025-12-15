// Settings 页面主要 JavaScript 逻辑

function updateTimeoutLabel(val) {
    document.getElementById('timeout-label').innerText = val + "秒";
}

function updateBrightnessLabel(val) {
    document.getElementById('brightness-label').innerText = val + "%";
}

async function saveSettings() {
    const btn = document.querySelector('.sunny-btn');
    const originalText = btn.innerText;
    btn.innerText = '保存中...';
    btn.disabled = true;

    try {
        // 读取前端设置
        const settings = {
            pir_enabled: document.getElementById('pir-switch').checked,
            auto_brightness_enabled: document.getElementById('auto-bright-switch').checked,
            brightness: parseInt(document.getElementById('brightness-range').value),
            no_motion_timeout: parseInt(document.getElementById('timeout-range').value)
        };

        // 调用后端 API 保存设置
        const response = await fetch('/api/control/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });

        const data = await response.json();

        if (data.success) {
            btn.innerText = '已保存！';
            btn.style.background = '#84fab0'; // 变绿
            console.log('设置已保存:', data.settings);
        } else {
            btn.innerText = '保存失败';
            btn.style.background = '#ff6b6b'; // 变红
            console.error('保存失败:', data.error);
        }
    } catch (e) {
        console.error('保存设置时出错:', e);
        btn.innerText = '保存失败';
        btn.style.background = '#ff6b6b';
    }

    // 恢复按钮状态
    setTimeout(() => {
        btn.innerText = originalText;
        btn.style.background = ''; // 恢复渐变
        btn.disabled = false;
    }, 2000);
}

// === 加载智能控制设置 ===
async function loadControlSettings() {
    try {
        const res = await fetch('/api/control/settings');
        const settings = await res.json();

        if (settings.error) {
            console.error('加载设置失败:', settings.error);
            return;
        }

        // 更新前端控件状态
        document.getElementById('pir-switch').checked = settings.pir_enabled;
        document.getElementById('auto-bright-switch').checked = settings.auto_brightness_enabled;
        document.getElementById('brightness-range').value = settings.current_brightness || 100;
        document.getElementById('brightness-label').innerText = (settings.current_brightness || 100) + '%';
        document.getElementById('timeout-range').value = settings.no_motion_timeout;
        document.getElementById('timeout-label').innerText = settings.no_motion_timeout + '秒';

        console.log('智能控制设置已加载:', settings);
    } catch (e) {
        console.error('加载智能控制设置失败:', e);
    }
}

// === 根据光照计算推荐亮度 ===
function calculateBrightnessFromLight(lightLevel) {
    // 新的亮度映射规则（更精细的分级）
    const brightnessMap = [
        { min: 0, max: 50, brightness: 10 },      // 很暗 → 10%
        { min: 50, max: 100, brightness: 30 },    // 较暗 → 30%
        { min: 100, max: 150, brightness: 50 },   // 正常 → 50%
        { min: 150, max: 200, brightness: 70 },   // 明亮 → 70%
        { min: 200, max: 100000, brightness: 100 } // 很亮 → 100%
    ];

    for (const range of brightnessMap) {
        if (lightLevel >= range.min && lightLevel < range.max) {
            return range.brightness;
        }
    }
    return 100; // 默认100%
}

// 当前显示的亮度值（用于平滑过渡）
let currentDisplayedBrightness = 100;

// === 平滑过渡亮度 ===
function smoothTransitionBrightness(targetBrightness) {
    const brightnessRange = document.getElementById('brightness-range');
    const brightnessLabel = document.getElementById('brightness-label');

    // 如果目标亮度和当前一样，不需要过渡
    if (currentDisplayedBrightness === targetBrightness) {
        return;
    }

    // 计算过渡方向和步长
    const step = currentDisplayedBrightness < targetBrightness ? 1 : -1;

    // 使用定时器逐步过渡
    const transitionInterval = setInterval(() => {
        currentDisplayedBrightness += step;

        // 更新UI
        brightnessRange.value = currentDisplayedBrightness;
        brightnessLabel.innerText = currentDisplayedBrightness + '%';

        // 到达目标值，停止过渡
        if (currentDisplayedBrightness === targetBrightness) {
            clearInterval(transitionInterval);
        }
    }, 20); // 每20ms变化1%，60%→30%需要600ms
}

// === 更新自动亮度 ===
async function updateAutoBrightness() {
    try {
        // 检查自动亮度是否开启
        const autoEnabled = document.getElementById('auto-bright-switch').checked;
        if (!autoEnabled) {
            return; // 自动亮度关闭，不更新滑块
        }

        // 获取当前传感器数据
        const res = await fetch('/api/sensors/current');
        const data = await res.json();

        if (data.light_level !== null && data.light_level !== undefined) {
            const lightLevel = data.light_level;
            const recommendedBrightness = calculateBrightnessFromLight(lightLevel);

            console.log(`光照: ${lightLevel.toFixed(1)} lux → 推荐亮度: ${recommendedBrightness}%`);

            // 平滑过渡到目标亮度
            smoothTransitionBrightness(recommendedBrightness);
        }
    } catch (e) {
        console.error('更新自动亮度失败:', e);
    }
}

// === 获取真实系统信息 (新增逻辑) ===
async function loadSystemInfo() {
    try {
        const res = await fetch('/api/system/info');
        const data = await res.json();

        document.getElementById('sys-ip').innerText = data.ip;
        document.getElementById('sys-uptime').innerText = data.uptime;
        document.getElementById('sys-disk').innerText = "可用 " + data.disk_free;
        document.getElementById('sys-version').innerText = data.version;
    } catch (e) {
        console.error("获取系统信息失败", e);
        document.getElementById('sys-ip').innerText = "获取失败";
    }
}

// 页面加载后执行
document.addEventListener('DOMContentLoaded', () => {
    // 加载智能控制设置
    loadControlSettings();

    // 加载系统信息
    loadSystemInfo();
    setInterval(loadSystemInfo, 1000);

    // 定期更新自动亮度（每2秒检查一次光照）
    updateAutoBrightness();
    setInterval(updateAutoBrightness, 2000);

    // 监听自动亮度开关变化
    document.getElementById('auto-bright-switch').addEventListener('change', (e) => {
        if (e.target.checked) {
            console.log('自动亮度已开启，将根据光照调节');
            updateAutoBrightness(); // 立即更新一次
        } else {
            console.log('自动亮度已关闭，手动控制亮度');
        }
    });
});
