// === 初始化粒子背景 ===
tsParticles.load("tsparticles", {
    fpsLimit: 60,
    interactivity: {
        events: {
            onClick: { enable: true, mode: "push" },
            onHover: { enable: true, mode: "grab" },
            resize: true,
        },
        modes: {
            push: { quantity: 4 },
            grab: { distance: 140, links: { opacity: 0.5 } },
        },
    },
    particles: {
        color: { value: "#ffffff" },
        links: {
            color: "#ffffff",
            distance: 150,
            enable: true,
            opacity: 0.3,
            width: 1,
        },
        move: {
            direction: "none",
            enable: true,
            outModes: { default: "bounce" },
            random: false,
            speed: 1.5,
            straight: false,
        },
        number: {
            density: { enable: true, area: 800 },
            value: 80,
        },
        opacity: { value: 0.5 },
        shape: { type: "circle" },
        size: { value: { min: 1, max: 4 } },
    },
    detectRetina: true,
    background: { color: "transparent" }
});


// === 交互逻辑 ===
const signUpButton = document.getElementById('signUp');
const signInButton = document.getElementById('signIn');
const container = document.getElementById('container');

// 切换面板
signUpButton.addEventListener('click', () => {
    container.classList.add("right-panel-active");
});

signInButton.addEventListener('click', () => {
    container.classList.remove("right-panel-active");
});

// === 注册 ===
async function handleRegister(event) {
    event.preventDefault();

    const name = document.getElementById('reg-name').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-pass').value.trim();
    const btn = event.target.querySelector('button[type="submit"]');

    if (!name || !email || !password) {
        Swal.fire({ icon: 'warning', title: '请填写完整', confirmButtonColor: '#fda085' });
        return;
    }

    const orgHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 注册中...';
    btn.disabled = true;

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password })
        });

        const data = await response.json();

        if (response.ok && data.success) {
            Swal.fire({
                icon: 'success',
                title: '注册成功',
                text: '欢迎加入魔镜大家庭',
                confirmButtonColor: '#fda085'
            }).then(() => {
                document.getElementById('reg-name').value = '';
                document.getElementById('reg-email').value = '';
                document.getElementById('reg-pass').value = '';
                container.classList.remove("right-panel-active");
            });
        } else {
            Swal.fire({
                icon: 'error',
                title: '注册失败',
                text: data.error || '请稍后重试',
                confirmButtonColor: '#ff6b6b'
            });
        }
    } catch (error) {
        console.error('注册错误:', error);
        Swal.fire({
            icon: 'error',
            title: '网络错误',
            text: '无法连接到服务器',
            confirmButtonColor: '#ff6b6b'
        });
    } finally {
        btn.innerHTML = orgHtml;
        btn.disabled = false;
    }
}

// === 登录 ===
async function handleLogin(event) {
    event.preventDefault();

    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-pass').value.trim();
    const btn = event.target.querySelector('button[type="submit"]');

    if (!email || !password) {
        Swal.fire({ icon: 'info', title: '请输入账号密码', confirmButtonColor: '#fda085' });
        return;
    }

    const orgHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 验证中...';
    btn.disabled = true;

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (response.ok && data.success) {
            Swal.fire({
                icon: 'success',
                title: `欢迎回来，${data.user.name}`,
                text: '正在进入系统...',
                timer: 1500,
                showConfirmButton: false
            }).then(() => {
                window.location.href = '/dashboard';
            });
        } else {
            Swal.fire({
                icon: 'error',
                title: '登录失败',
                text: data.error || '账号不存在或密码错误',
                confirmButtonColor: '#ff6b6b'
            });
        }
    } catch (error) {
        console.error('登录错误:', error);
        Swal.fire({
            icon: 'error',
            title: '网络错误',
            text: '无法连接到服务器',
            confirmButtonColor: '#ff6b6b'
        });
    } finally {
        btn.innerHTML = orgHtml;
        btn.disabled = false;
    }
}