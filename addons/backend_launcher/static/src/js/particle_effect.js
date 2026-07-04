/** @odoo-module */

export class ParticleEffect {
  constructor(config) {
    // config bây giờ là object được truyền từ session (do ir_http.py tạo ra)
    this.config = config || {};
    this.particles = [];
    
    // Mobile detection - reduce particles for performance
    this.isMobile = window.innerWidth <= 768 || 
                    ('ontouchstart' in window) || 
                    (navigator.maxTouchPoints > 0);
    this.maxParticles = this.isMobile ? 15 : 40;
    
    this.container = null;
    this.animationId = null;
    this.isRunning = false;
    this.isPaused = false;
    
    // Page Visibility API handlers
    this._handleVisibilityChange = this._onVisibilityChange.bind(this);
  }

  /**
   * Handle page visibility change to pause/resume particles
   * This improves battery life and performance when tab is hidden
   */
  _onVisibilityChange() {
    if (document.hidden) {
      this.pause();
    } else {
      this.resume();
    }
  }

  /**
   * Pause particle animation without destroying particles
   */
  pause() {
    if (!this.isPaused && this.isRunning) {
      this.isPaused = true;
      if (this.animationId) {
        cancelAnimationFrame(this.animationId);
        this.animationId = null;
      }
      console.log('[Particles] Paused - tab hidden');
    }
  }

  /**
   * Resume particle animation
   */
  resume() {
    if (this.isPaused && this.isRunning) {
      this.isPaused = false;
      this.animate();
      console.log('[Particles] Resumed - tab visible');
    }
  }

  random(min, max) {
    return Math.random() * (max - min) + min;
  }

  createParticle() {
    const particle = document.createElement("div");
    particle.className = "particle-effect";

    // Validation config
    if (!this.config || typeof this.config !== "object") {
      this.config = {};
    }

    // Hỗ trợ nhiều particles - Chọn ngẫu nhiên 1 particle config
    let particleConfig = this.config;
    if (this.config.particles && Array.isArray(this.config.particles) && this.config.particles.length > 0) {
      // Chọn ngẫu nhiên 1 config từ array
      particleConfig = this.config.particles[Math.floor(Math.random() * this.config.particles.length)];
    }

    // Lấy thông tin từ config (hoặc fallback nếu là config cũ)
    const sizeConfig = particleConfig.size || this.config.size || [15, 25];
    const speedConfig = particleConfig.speed || this.config.speed || [1, 3];
    const opacityConfig = particleConfig.opacity || this.config.opacity || [0.5, 1];
    const colors = particleConfig.color || this.config.color || ["#ffffff"];
    const char = particleConfig.char || this.config.char || "❄️";

    // --- THUẬT TOÁN PHÂN BIỆT TEXT VÀ ICON ---
    // Lấy mã của ký tự đầu tiên
    const charCode = char.codePointAt(0);

    // Nếu mã < 256 (Bảng mã ASCII cơ bản: a-z, 0-9, . , [ ] ...) -> Là Text -> Cho xoay
    // Nếu mã > 256 (Unicode: Emoji, Tiếng Việt có dấu, Ký tự lạ) -> Là Icon -> Không xoay
    // Lưu ý: Nếu muốn Tiếng Việt có dấu cũng xoay thì tăng giới hạn lên (ví dụ < 8000)
    const shouldSpin = charCode < 256;
    // ------------------------------------------

    const size = this.random(sizeConfig[0], sizeConfig[1]);
    const containerWidth = this.container
      ? this.container.offsetWidth
      : window.innerWidth;
    const startX = this.random(0, containerWidth);
    const speed = this.random(speedConfig[0], speedConfig[1]);
    const opacity = this.random(opacityConfig[0], opacityConfig[1]);

    particle.innerHTML = char;
    particle.style.cssText = `
            position: absolute;
            left: ${startX}px;
            top: -50px;
            font-size: ${size}px;
            opacity: ${opacity};
            pointer-events: none;
            z-index: 10;
            user-select: none;
            color: ${colors[Math.floor(Math.random() * colors.length)]};
        `;

    this.container.appendChild(particle);

    return {
      element: particle,
      x: startX,
      y: -50,
      speed: speed,
      swingSpeed: this.random(1, 3),
      swingOffset: this.random(0, Math.PI * 2),

      // Nếu là Text thì xoay ngẫu nhiên lúc đầu, Icon thì đứng thẳng (0)
      rotation: shouldSpin ? this.random(0, 360) : 0,
      shouldSpin: shouldSpin, // Lưu trạng thái này để dùng ở hàm update

      opacity: opacity,
    };
  }

  updateParticle(particle) {
    particle.y += particle.speed;

    // Hiệu ứng đung đưa (Swing) - Vẫn giữ lại cho cả Icon để rơi tự nhiên (như lá rơi)
    // Nếu bạn muốn Icon rơi thẳng đuột như mưa thì cũng bọc cái này vào if (particle.shouldSpin)
    particle.x +=
      Math.sin(particle.y * 0.01 + particle.swingOffset) * particle.swingSpeed;

    // --- CHỈ XOAY NẾU ĐƯỢC PHÉP ---
    if (particle.shouldSpin) {
      particle.rotation += 1; // Tốc độ xoay
    }
    // -----------------------------

    particle.element.style.transform = `translate(${particle.x}px, ${particle.y}px) rotate(${particle.rotation}deg)`;

    // Reset khi rơi hết màn hình
    const containerHeight = this.container
      ? this.container.offsetHeight
      : window.innerHeight;
    const containerWidth = this.container
      ? this.container.offsetWidth
      : window.innerWidth;

    if (particle.y > containerHeight + 50) {
      particle.y = -50;
      particle.x = this.random(0, containerWidth);
      // Reset rotation về ngẫu nhiên nếu là text, về 0 nếu là icon
      particle.rotation = particle.shouldSpin ? this.random(0, 360) : 0;
    }
  }

  start(containerElement = null) {
    if (this.isRunning) return;

    // Register visibility change listener for pause/resume
    document.addEventListener('visibilitychange', this._handleVisibilityChange);
    
    console.log(`[Particles] Starting with ${this.maxParticles} particles (mobile: ${this.isMobile})`);

    // Logic tạo container giữ nguyên
    this.container = document.createElement("div");
    this.container.className = "particle-container-local";
    this.container.style.cssText = `
            position: absolute;
            top: 0; left: 0; width: 100%; height: 100%;
            pointer-events: none; z-index: 1; overflow: hidden;
        `;

    if (containerElement) {
      containerElement.appendChild(this.container);
    } else {
      document.body.appendChild(this.container);
    }

    // Tạo particles
    for (let i = 0; i < this.maxParticles; i++) {
      const p = this.createParticle();
      const maxHeight = containerElement
        ? containerElement.offsetHeight
        : window.innerHeight;
      p.y = this.random(-50, maxHeight);
      this.particles.push(p);
    }

    this.isRunning = true;
    this.isPaused = false;
    this.animate();
  }

  animate() {
    if (!this.isRunning || this.isPaused) return;
    this.particles.forEach((p) => this.updateParticle(p));
    this.animationId = requestAnimationFrame(() => this.animate());
  }

  stop() {
    // Remove visibility listener
    document.removeEventListener('visibilitychange', this._handleVisibilityChange);
    
    this.isRunning = false;
    this.isPaused = false;
    if (this.animationId) cancelAnimationFrame(this.animationId);
    if (this.container) {
      this.container.remove();
      this.container = null;
    }
    this.particles = [];
    console.log('[Particles] Stopped');
  }
}
