/**
 * Episode- & Scene-Specific 60 FPS HTML5 Canvas Scientific Animation Renderer
 * Renders 8 Episodes × 4 Scenes = 32 distinct, scientifically accurate animations
 * locked directly to `sceneRatio` (0..1 from real TTS audio currentTime/duration) and continuous `tick`.
 */

function roundRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function drawBadgeLabel(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  text: string,
  bg = 'rgba(15, 23, 42, 0.82)',
  fg = '#F8FAFC'
) {
  ctx.save();
  ctx.font = 'bold 11px "Be Vietnam Pro", Inter, sans-serif';
  const padX = 9;
  const tw = ctx.measureText(text).width;
  roundRectPath(ctx, x, y, tw + padX * 2, 22, 8);
  ctx.fillStyle = bg;
  ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.25)';
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.fillStyle = fg;
  ctx.fillText(text, x + padX, y + 14.5);
  ctx.restore();
}

function drawH2OMolecule(ctx: CanvasRenderingContext2D, x: number, y: number, scale = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  // Hydrogen atoms
  ctx.fillStyle = '#E0F2FE';
  ctx.beginPath();
  ctx.arc(-6, -4, 3.4, 0, Math.PI * 2);
  ctx.arc(6, -4, 3.4, 0, Math.PI * 2);
  ctx.fill();
  // Oxygen atom
  ctx.fillStyle = '#0284C7';
  ctx.beginPath();
  ctx.arc(0, 1, 5.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

export function drawScienceFilmFrame(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  epNum: number,
  sceneIdx: number,
  sceneRatio: number, // 0..1 locked to spoken TTS audio progress!
  tick: number
) {
  ctx.clearRect(0, 0, w, h);
  const p = Math.max(0, Math.min(1, sceneRatio));

  switch (epNum) {
    // =========================================================================
    // EPISODE 1: VÒNG TUẦN HOÀN CỦA NƯỚC & SỰ SỐNG TRÊN TRÁI ĐẤT
    // =========================================================================
    case 1: {
      const sky = ctx.createLinearGradient(0, 0, 0, h);
      sky.addColorStop(0, sceneIdx === 2 ? '#1E3A8A' : '#0284C7');
      sky.addColorStop(0.56, sceneIdx === 2 ? '#64748B' : '#BAE6FD');
      sky.addColorStop(0.58, '#0EA5E9');
      sky.addColorStop(1, '#0756A5');
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, h);

      // Sun & thermal rays (strongest in Scene 0 Evaporation)
      if (sceneIdx !== 2) {
        const sunX = w - 72;
        const sunY = 48;
        ctx.fillStyle = 'rgba(250, 204, 21, 0.24)';
        ctx.beginPath();
        ctx.arc(sunX, sunY, 36 + Math.sin(tick * 0.08) * 4, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#FACC15';
        ctx.beginPath();
        ctx.arc(sunX, sunY, 22, 0, Math.PI * 2);
        ctx.fill();

        if (sceneIdx === 0) {
          ctx.strokeStyle = 'rgba(253, 224, 71, 0.5)';
          ctx.lineWidth = 2;
          for (let r = 0; r < 4; r++) {
            ctx.beginPath();
            ctx.moveTo(sunX - 24, sunY + 18);
            ctx.lineTo(140 + r * 85, h * 0.62);
            ctx.stroke();
          }
        }
      }

      // Forested Mountains & Underground Aquifer Cross-Section
      ctx.fillStyle = '#15803D';
      ctx.beginPath();
      ctx.moveTo(0, h * 0.58);
      ctx.lineTo(95, h * 0.25);
      ctx.lineTo(210, h * 0.58);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = '#22C55E';
      ctx.beginPath();
      ctx.moveTo(115, h * 0.58);
      ctx.lineTo(225, h * 0.32);
      ctx.lineTo(335, h * 0.58);
      ctx.closePath();
      ctx.fill();

      // Forest trees on watershed slope
      for (let tx = 45; tx <= 255; tx += 35) {
        const ty = h * 0.48 + (tx % 2) * 10;
        ctx.fillStyle = '#14532D';
        ctx.fillRect(tx - 2, ty, 4, 12);
        ctx.fillStyle = '#16A34A';
        ctx.beginPath();
        ctx.arc(tx, ty - 4, 10, 0, Math.PI * 2);
        ctx.fill();
      }

      if (sceneIdx === 0) {
        // Scene 0: Solar radiation evaporating H2O molecules upward
        for (let i = 0; i < 12; i++) {
          const mx = 160 + i * 31;
          const my = h * 0.78 - ((tick * 1.4 + i * 24) % 135);
          drawH2OMolecule(ctx, mx, my, 0.9);
          ctx.strokeStyle = 'rgba(224,242,254,0.65)';
          ctx.beginPath();
          ctx.moveTo(mx, my + 12);
          ctx.lineTo(mx, my + 24);
          ctx.stroke();
        }
        drawBadgeLabel(ctx, w - 215, 92, '1. Bốc hơi (Evaporation · H₂O ↑)', 'rgba(3,105,161,0.9)');
      } else if (sceneIdx === 1) {
        // Scene 1: Upper cool air isotherm & H2O condensing into growing clouds
        ctx.strokeStyle = 'rgba(186, 230, 253, 0.8)';
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        ctx.moveTo(20, 86);
        ctx.lineTo(w - 20, 86);
        ctx.stroke();
        ctx.setLineDash([]);
        drawBadgeLabel(ctx, w - 235, 94, 'Tầng khí lạnh → Ngưng tụ tạo mây', 'rgba(30,58,138,0.88)');

        const cloudGrow = 0.8 + p * 0.45;
        const cx = 250 + Math.sin(tick * 0.03) * 14;
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.arc(cx, 54, 24 * cloudGrow, 0, Math.PI * 2);
        ctx.arc(cx + 28, 48, 30 * cloudGrow, 0, Math.PI * 2);
        ctx.arc(cx + 58, 55, 22 * cloudGrow, 0, Math.PI * 2);
        ctx.fill();
      } else if (sceneIdx === 2) {
        // Scene 2: Rain falling + Surface runoff + Underground Aquifer infiltration
        ctx.fillStyle = '#475569';
        ctx.beginPath();
        ctx.arc(170, 46, 26, 0, Math.PI * 2);
        ctx.arc(204, 42, 32, 0, Math.PI * 2);
        ctx.arc(240, 48, 25, 0, Math.PI * 2);
        ctx.fill();

        // Falling rain streaks
        ctx.strokeStyle = '#7DD3FC';
        ctx.lineWidth = 2;
        for (let i = 0; i < 22; i++) {
          const rx = 90 + (i * 19) % 240;
          const ry = 68 + ((tick * 4 + i * 29) % 115);
          ctx.beginPath();
          ctx.moveTo(rx, ry);
          ctx.lineTo(rx - 5, ry + 13);
          ctx.stroke();
        }

        // Soil & Underground Aquifer cutaway on left
        ctx.fillStyle = '#78350F';
        ctx.fillRect(0, h * 0.58, 250, h * 0.22);
        ctx.fillStyle = '#0284C7';
        ctx.fillRect(0, h * 0.8, 250, h * 0.2);
        drawBadgeLabel(ctx, 130, h * 0.62, 'Thấm xuống tầng nước ngầm (Aquifer)', 'rgba(21,128,61,0.92)');
      } else {
        // Scene 3: Earth's <1% Usable Freshwater Distribution Bar
        roundRectPath(ctx, 145, 42, 375, 118, 16);
        ctx.fillStyle = 'rgba(15, 23, 42, 0.84)';
        ctx.fill();
        ctx.fillStyle = '#F8FAFC';
        ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
        ctx.fillText('PHÂN BỐ NƯỚC TRÊN TRÁI ĐẤT (EARTH WATER)', 165, 66);

        // Bar segments
        ctx.fillStyle = '#1D4ED8';
        ctx.fillRect(165, 80, 270, 22);
        ctx.fillStyle = '#93C5FD';
        ctx.fillRect(437, 80, 44, 22);
        ctx.fillStyle = '#FACC15';
        ctx.fillRect(483, 80, 16, 22);

        ctx.font = 'bold 11px "Be Vietnam Pro", sans-serif';
        ctx.fillStyle = '#BAE6FD';
        ctx.fillText('97.5% Nước biển mặn', 165, 122);
        ctx.fillStyle = '#E0F2FE';
        ctx.fillText('1.75% Băng hà', 312, 122);
        ctx.fillStyle = '#FDE047';
        ctx.fillText('< 1% Nước ngọt dùng được!', 410, 142);
      }
      break;
    }

    // =========================================================================
    // EPISODE 2: CHIẾC VÒI NƯỚC BIẾT KHÓC (PHÁT HIỆN RÒ RỈ & AERATOR)
    // =========================================================================
    case 2: {
      const bg = ctx.createLinearGradient(0, 0, 0, h);
      bg.addColorStop(0, '#E0F2FE');
      bg.addColorStop(1, '#BAE6FD');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      // School washroom tile grid
      ctx.strokeStyle = 'rgba(2, 132, 199, 0.14)';
      ctx.lineWidth = 1;
      for (let gx = 0; gx < w; gx += 40) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
        ctx.stroke();
      }
      for (let gy = 0; gy < h; gy += 40) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
        ctx.stroke();
      }

      if (sceneIdx === 0) {
        // Scene 0: Close-up Faucet Valve Cutaway + Worn Gasket + Filling 250mL Beaker
        ctx.fillStyle = '#64748B';
        ctx.fillRect(180, 62, 130, 26);
        ctx.fillRect(282, 62, 28, 52);
        // Handle
        ctx.fillStyle = '#334155';
        ctx.fillRect(218, 38, 44, 10);
        ctx.fillRect(236, 48, 8, 16);

        // Worn red gasket pulsing alert
        ctx.fillStyle = '#EF4444';
        ctx.fillRect(228, 66, 24, 6);
        ctx.strokeStyle = '#DC2626';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(240, 69, 18 + Math.sin(tick * 0.15) * 4, 0, Math.PI * 2);
        ctx.stroke();
        drawBadgeLabel(ctx, 135, 12, '⚠ Gioăng cao su lão hóa → Rò rỉ ngầm', '#DC2626');

        // Falling water drop
        const dropY = 118 + ((tick * 2.8) % 68);
        ctx.fillStyle = '#0284C7';
        ctx.beginPath();
        ctx.arc(296, dropY, 6, 0, Math.PI * 2);
        ctx.fill();

        // 250 mL Graduated Beaker filling with sceneRatio!
        const bx = 258;
        const by = 135;
        const bw = 76;
        const bh = 86;
        const fillH = Math.max(12, bh * (0.2 + p * 0.72));
        ctx.fillStyle = 'rgba(14, 165, 233, 0.55)';
        ctx.fillRect(bx + 3, by + bh - fillH, bw - 6, fillH);
        ctx.strokeStyle = '#0F172A';
        ctx.lineWidth = 2.5;
        ctx.strokeRect(bx, by, bw, bh);
        drawBadgeLabel(ctx, 355, 150, `Cốc 250 mL: ${Math.round(50 + p * 200)} mL / 15 phút`, '#0756A5');
        drawBadgeLabel(ctx, 355, 180, 'Thất thoát: 24 L/ngày · 720 L/tháng!', '#B45309');
      } else if (sceneIdx === 1) {
        // Scene 1: Hidden Leak Test with Spinning Master Water Meter
        ctx.strokeStyle = '#0284C7';
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.moveTo(80, 120);
        ctx.lineTo(480, 120);
        ctx.stroke();

        // Master Water Meter Dial
        const mx = 270;
        const my = 120;
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.arc(mx, my, 54, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#1D4ED8';
        ctx.lineWidth = 6;
        ctx.stroke();

        // Spinning red leak-indicator star wheel
        ctx.save();
        ctx.translate(mx, my);
        ctx.rotate(tick * 0.14);
        ctx.fillStyle = '#EF4444';
        for (let k = 0; k < 6; k++) {
          ctx.rotate(Math.PI / 3);
          ctx.fillRect(-3, -34, 6, 68);
        }
        ctx.restore();
        drawBadgeLabel(ctx, 145, 24, 'Tất cả vòi đã KHÓA nhưng kim đồng hồ vẫn quay → Có rò rỉ ngầm!', '#1E3A8A');
      } else if (sceneIdx === 2) {
        // Scene 2: Standard Tap vs Aerator Tap Comparison
        // Left: Standard heavy stream
        ctx.fillStyle = '#64748B';
        ctx.fillRect(150, 48, 60, 18);
        ctx.fillStyle = 'rgba(2, 132, 199, 0.85)';
        ctx.fillRect(184, 66, 22, 125);
        drawBadgeLabel(ctx, 125, 196, 'Vòi thường: 10.0 L/phút', '#475569');

        // Right: Aerator air-mixed soft stream
        ctx.fillStyle = '#16A34A';
        ctx.fillRect(360, 48, 60, 18);
        ctx.fillStyle = 'rgba(56, 189, 248, 0.55)';
        ctx.fillRect(394, 66, 20, 125);
        // White air micro-bubbles inside aerator stream
        ctx.fillStyle = '#FFFFFF';
        for (let b = 0; b < 14; b++) {
          const by = 72 + ((tick * 2.5 + b * 14) % 112);
          ctx.beginPath();
          ctx.arc(398 + (b % 3) * 5, by, 2.3, 0, Math.PI * 2);
          ctx.fill();
        }
        drawBadgeLabel(ctx, 325, 196, 'Đầu tạo bọt Aerator: 5.8 L/phút (-42%)', '#15803D');
      } else {
        // Scene 3: Repaired Leak & Community Savings Counter
        roundRectPath(ctx, 145, 48, 370, 128, 18);
        ctx.fillStyle = '#0756A5';
        ctx.fill();
        ctx.fillStyle = '#FDE047';
        ctx.font = 'bold 24px "Be Vietnam Pro", sans-serif';
        ctx.fillText(`+${Math.round(720 + p * 7920).toLocaleString('vi-VN')} LÍT NƯỚC SẠCH`, 175, 102);
        ctx.fillStyle = '#E0F2FE';
        ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Được cứu mỗi năm chỉ nhờ thay 1 gioăng vòi bị rò!', 175, 136);
      }
      break;
    }

    // =========================================================================
    // EPISODE 3: DÒNG SÔNG ĐANG KÊU CỨU (Ô NHIỄM NHỰA, PHÚ DƯỠNG & PHỤC HỒI)
    // =========================================================================
    case 3: {
      const polluted = sceneIdx <= 1;
      const sky = ctx.createLinearGradient(0, 0, 0, h);
      sky.addColorStop(0, polluted ? '#64748B' : '#0EA5E9');
      sky.addColorStop(0.42, polluted ? '#CBD5E1' : '#E0F2FE');
      sky.addColorStop(0.44, polluted ? '#4D7C0F' : '#0284C7');
      sky.addColorStop(1, polluted ? '#365314' : '#0756A5');
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, h);

      if (sceneIdx === 0) {
        // Storm drain pipe discharging street plastic bottles into canal
        ctx.fillStyle = '#475569';
        ctx.fillRect(0, h * 0.34, 115, 36);
        for (let i = 0; i < 6; i++) {
          const bx = 110 + ((tick * 1.8 + i * 72) % (w - 140));
          const by = h * 0.52 + Math.sin(tick * 0.08 + i) * 7;
          roundRectPath(ctx, bx, by, 26, 11, 4);
          ctx.fillStyle = i % 2 === 0 ? '#F8FAFC' : '#FDE047';
          ctx.fill();
          ctx.fillStyle = '#EF4444';
          ctx.fillRect(bx + 24, by + 2, 4, 7);
        }
        drawBadgeLabel(ctx, 145, 22, 'Rác nhựa đường phố cuốn qua cống thoát nước ra sông', '#B91C1C');
      } else if (sceneIdx === 1) {
        // Eutrophication: thick green algal mat blocking sunlight + low DO meter
        ctx.fillStyle = '#65A30D';
        ctx.fillRect(0, h * 0.43, w, 18);
        drawBadgeLabel(ctx, 145, 20, 'Phú dưỡng (Eutrophication): Tảo nở hoa che kín mặt nước', '#3F6212');
        drawBadgeLabel(ctx, 325, h * 0.56, `Oxy hòa tan DO giảm thấp: ${(4.2 - p * 2.5).toFixed(1)} mg/L ⚠`, '#DC2626');
      } else if (sceneIdx === 2) {
        // Solar Floating Trash Skimmer collecting surface plastics
        const sx = 240 + Math.sin(tick * 0.03) * 35;
        roundRectPath(ctx, sx, h * 0.38, 110, 34, 8);
        ctx.fillStyle = '#FACC15';
        ctx.fill();
        // Blue solar panel on top
        ctx.fillStyle = '#1E3A8A';
        ctx.fillRect(sx + 14, h * 0.34, 82, 10);
        drawBadgeLabel(ctx, 145, 22, 'Phao thu gom rác nổi năng lượng mặt trời ngăn vi nhựa', '#0369A1');
      } else {
        // Restored vibrant clean river with swimming fish & DO = 7.8 mg/L
        for (let f = 0; f < 6; f++) {
          const fx = (120 + f * 78 + tick * 1.6) % (w - 50);
          const fy = h * 0.58 + (f % 2) * 28 + Math.sin(tick * 0.1 + f) * 5;
          ctx.fillStyle = '#FB923C';
          ctx.beginPath();
          ctx.ellipse(fx, fy, 13, 6.5, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.beginPath();
          ctx.moveTo(fx - 12, fy);
          ctx.lineTo(fx - 20, fy - 6);
          ctx.lineTo(fx - 20, fy + 6);
          ctx.closePath();
          ctx.fill();
        }
        drawBadgeLabel(ctx, 150, 22, '✓ Hệ sinh thái phục hồi: Nước trong · DO = 7.8 mg/L', '#15803D');
      }
      break;
    }

    // =========================================================================
    // EPISODE 4: PHÒNG THÍ NGHIỆM SẮC MÀU (THANG pH, ANTHOCYANIN & CIEDE2000)
    // =========================================================================
    case 4: {
      ctx.fillStyle = '#0F172A';
      ctx.fillRect(0, 0, w, h);

      const PH_COLORS = [
        '#DC2626', '#EA580C', '#F97316', '#F59E0B', '#EAB308',
        '#84CC16', '#4ADE80', '#22C55E', '#14B8A6', '#06B6D4',
        '#0284C7', '#2563EB', '#4F46E5', '#7C3AED', '#581C87',
      ];

      if (sceneIdx === 0) {
        // 15-tube pH 0..14 Rainbow Spectrum
        drawBadgeLabel(ctx, 145, 18, 'Thang đo pH 0 – 14: Axit (<7) · Trung tính (=7) · Kiềm (>7)', '#1E293B');
        PH_COLORS.forEach((col, idx) => {
          const tx = 135 + idx * 27;
          const ty = 72;
          const active = Math.floor(p * 15) === idx;
          ctx.fillStyle = col;
          roundRectPath(ctx, tx, ty - (active ? 10 : 0), 20, 96, 8);
          ctx.fill();
          ctx.fillStyle = '#E2E8F0';
          ctx.font = 'bold 10px sans-serif';
          ctx.fillText(String(idx), tx + 5, ty + 112);
        });
      } else if (sceneIdx === 1) {
        // Natural Anthocyanin Extract into 3 Beakers (Lemon, Tap Water, Baking Soda)
        const samples = [
          { x: 165, label: 'Chanh (pH ~ 3)', col: '#F43F5E' },
          { x: 295, label: 'Nước máy (pH ~ 7)', col: '#8B5CF6' },
          { x: 425, label: 'Xà phòng (pH ~ 10)', col: '#10B981' },
        ];
        drawBadgeLabel(ctx, 145, 18, 'Sắc tố Anthocyanin tự nhiên (Bắp cải tím & Hoa đậu biếc)', '#6D28D9');
        samples.forEach((s) => {
          ctx.fillStyle = s.col;
          roundRectPath(ctx, s.x, 96, 76, 82, 10);
          ctx.fill();
          ctx.strokeStyle = '#F8FAFC';
          ctx.lineWidth = 2;
          ctx.stroke();
          drawBadgeLabel(ctx, s.x - 10, 186, s.label, 'rgba(30,41,59,0.92)');
        });
      } else if (sceneIdx === 2) {
        // Von Kries White Balance + CIE L*a*b* ΔE00 Scanner Viewfinder
        roundRectPath(ctx, 160, 42, 345, 152, 14);
        ctx.fillStyle = '#F8FAFC';
        ctx.fill();
        ctx.fillStyle = '#0F172A';
        ctx.font = 'bold 11px "Be Vietnam Pro", sans-serif';
        ctx.fillText('THẺ THAM CHIẾU TRẮNG (VON KRIES WB)', 178, 64);

        // Simulated test strip + reagent pad
        ctx.fillStyle = '#E2E8F0';
        ctx.fillRect(200, 92, 190, 28);
        ctx.fillStyle = '#22C55E';
        ctx.fillRect(356, 92, 34, 28);

        // Moving AI Laser Scan Line synced with sceneRatio
        const scanX = 185 + p * 295;
        ctx.strokeStyle = '#EF4444';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(scanX, 46);
        ctx.lineTo(scanX, 188);
        ctx.stroke();
        drawBadgeLabel(ctx, 178, 148, 'CIE L*a*b* → pH ≈ 7.0 · Sai số màu ΔE00 = 1.40', '#0369A1');
      } else {
        // Scientific Warning Shield
        roundRectPath(ctx, 145, 48, 380, 128, 16);
        ctx.fillStyle = '#7F1D1D';
        ctx.fill();
        ctx.strokeStyle = '#FCA5A5';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = '#FEF08A';
        ctx.font = 'bold 15px "Be Vietnam Pro", sans-serif';
        ctx.fillText('⚠ QUY TẮC VÀNG KHOA HỌC:', 168, 82);
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Chỉ số pH = 7 KHÔNG chứng minh nước uống được trực tiếp!', 168, 110);
        ctx.fillText('Cần xét nghiệm vi sinh (E. coli), kim loại nặng & đun sôi/lọc chuẩn.', 168, 134);
      }
      break;
    }

    // =========================================================================
    // EPISODE 5: NHÀ MÁY LỌC NƯỚC TÍ HON (CỘT LỌC ĐA TẦNG & THAN HOẠT TÍNH)
    // =========================================================================
    case 5: {
      const bg = ctx.createLinearGradient(0, 0, 0, h);
      bg.addColorStop(0, '#ECFEFF');
      bg.addColorStop(1, '#CFFAFE');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      // Transparent Filtration Column
      const cx = 215;
      const layers = [
        { y: 34, h: 32, col: '#9CA3AF', name: '1. Sỏi thô (Giữ lá vụn, cặn lớn)', activeAt: 0 },
        { y: 66, h: 34, col: '#FACC15', name: '2. Cát thạch anh (Giữ bùn lơ lửng)', activeAt: 1 },
        { y: 100, h: 36, col: '#1E293B', name: '3. Than hoạt tính (Hấp phụ mùi & màu)', activeAt: 2 },
        { y: 136, h: 24, col: '#F8FAFC', name: '4. Bông lọc & Sỏi đỡ → Nước trong 96%', activeAt: 3 },
      ];

      layers.forEach((ly) => {
        ctx.fillStyle = ly.col;
        ctx.fillRect(cx, ly.y, 115, ly.h);
        const isCurrent = sceneIdx === ly.activeAt;
        if (isCurrent) {
          ctx.strokeStyle = '#0284C7';
          ctx.lineWidth = 3;
          ctx.strokeRect(cx - 2, ly.y - 1, 119, ly.h + 2);
        }
        drawBadgeLabel(
          ctx,
          345,
          ly.y + 4,
          ly.name,
          isCurrent ? '#0756A5' : 'rgba(15,23,42,0.65)',
          isCurrent ? '#FDE047' : '#F8FAFC'
        );
      });

      ctx.strokeStyle = '#0369A1';
      ctx.lineWidth = 3;
      ctx.strokeRect(cx, 24, 115, 140);

      // Clean filtrate beaker below column
      ctx.fillStyle = 'rgba(56, 189, 248, 0.72)';
      ctx.fillRect(cx + 22, 186, 70, 32);
      ctx.strokeRect(cx + 20, 174, 74, 46);

      // Percolating water drops changing from turbid brown at top to crystal blue at bottom!
      for (let d = 0; d < 8; d++) {
        const dy = 26 + ((tick * 1.6 + d * 24) % 162);
        ctx.fillStyle = dy < 66 ? '#92400E' : dy < 100 ? '#D97706' : '#0284C7';
        ctx.beginPath();
        ctx.arc(cx + 18 + (d * 13) % 82, dy, 3.5, 0, Math.PI * 2);
        ctx.fill();
      }
      break;
    }

    // =========================================================================
    // EPISODE 6: HÀNH TRÌNH TÁI SINH CỦA NƯỚC (LÔNG HÚT RỄ – XYLEM – KHÍ KHỔNG)
    // =========================================================================
    case 6: {
      // Sky + Underground Soil split
      ctx.fillStyle = '#E0F2FE';
      ctx.fillRect(0, 0, w, h * 0.58);
      ctx.fillStyle = '#78350F';
      ctx.fillRect(0, h * 0.58, w, h * 0.42);

      // Plant Stem, Roots & Leaves
      ctx.strokeStyle = '#16A34A';
      ctx.lineWidth = 12;
      ctx.beginPath();
      ctx.moveTo(270, h * 0.62);
      ctx.lineTo(270, 62);
      ctx.stroke();

      // Root hairs in soil
      ctx.strokeStyle = '#FDE68A';
      ctx.lineWidth = 2.5;
      for (let r = -3; r <= 3; r++) {
        ctx.beginPath();
        ctx.moveTo(270, h * 0.62);
        ctx.quadraticCurveTo(270 + r * 22, h * 0.75, 270 + r * 36, h * 0.88);
        ctx.stroke();
      }

      // Green Leaves
      ctx.fillStyle = '#22C55E';
      ctx.beginPath();
      ctx.ellipse(232, 92, 34, 15, -0.35, 0, Math.PI * 2);
      ctx.ellipse(308, 78, 34, 15, 0.35, 0, Math.PI * 2);
      ctx.fill();

      // Glowing Blue Water Transport Stream (Root Hair -> Xylem -> Leaf Stomata)
      for (let i = 0; i < 9; i++) {
        const wy = h * 0.85 - ((tick * 1.7 + i * 22) % (h * 0.68));
        ctx.fillStyle = '#38BDF8';
        ctx.beginPath();
        ctx.arc(270, wy, 4, 0, Math.PI * 2);
        ctx.fill();
      }

      if (sceneIdx === 0) {
        drawBadgeLabel(ctx, 145, 18, '1. Lông hút rễ (Root hair) hấp thụ nước theo cơ chế Thẩm thấu (Osmosis)', '#15803D');
      } else if (sceneIdx === 1) {
        // Stomata Guard Cell Zoom Inset on Right
        roundRectPath(ctx, 365, 36, 165, 96, 14);
        ctx.fillStyle = '#14532D';
        ctx.fill();
        const poreOpen = 3 + Math.sin(tick * 0.08) * 2.5 + p * 3;
        ctx.strokeStyle = '#4ADE80';
        ctx.lineWidth = 8;
        ctx.beginPath();
        ctx.ellipse(448, 84, 24, 10 + poreOpen, 0, 0, Math.PI * 2);
        ctx.stroke();
        drawBadgeLabel(ctx, 372, 108, 'Khí khổng (Stomata)', '#065F46');
      } else if (sceneIdx === 2) {
        // Drip Irrigation Tubing right along root zone
        ctx.strokeStyle = '#0F172A';
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(150, h * 0.56);
        ctx.lineTo(430, h * 0.56);
        ctx.stroke();
        drawBadgeLabel(ctx, 145, 18, 'Tưới nhỏ giọt sát vùng rễ: Giảm 55% bay hơi lãng phí!', '#0369A1');
      } else {
        drawBadgeLabel(ctx, 145, 18, 'Tái sử dụng nước rửa rau sạch → Tiết kiệm 30 – 50 Lít/ngày!', '#0D9488');
      }
      break;
    }

    // =========================================================================
    // EPISODE 7: NGÔI TRƯỜNG XANH KHÔNG LÃNG PHÍ (THU NƯỚC MƯA & TÁCH ĐẦU MÙA)
    // =========================================================================
    case 7: {
      ctx.fillStyle = '#DBEAFE';
      ctx.fillRect(0, 0, w, h);

      // Green School Building & Blue Catchment Roof (200 m²)
      ctx.fillStyle = '#FEF3C7';
      ctx.fillRect(145, 92, 165, 110);
      ctx.fillStyle = '#0284C7';
      ctx.beginPath();
      ctx.moveTo(132, 92);
      ctx.lineTo(228, 38);
      ctx.lineTo(324, 92);
      ctx.closePath();
      ctx.fill();

      // Gutter + First-Flush Diverter Standpipe + Floating Orange Ball + Main 5,100L Tank
      ctx.strokeStyle = '#64748B';
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(318, 94);
      ctx.lineTo(356, 94);
      ctx.lineTo(356, 195); // First-flush vertical chamber
      ctx.moveTo(356, 122);
      ctx.lineTo(415, 122); // Clean water pipe to storage tank
      ctx.stroke();

      // Floating Orange Ball inside First-Flush Pipe (rises with sceneRatio to seal top!)
      const ballY = sceneIdx >= 1 ? 182 - p * 56 : 182;
      ctx.fillStyle = '#F97316';
      ctx.beginPath();
      ctx.arc(356, ballY, 6.5, 0, Math.PI * 2);
      ctx.fill();

      // Covered 5,100L Teal Rainwater Cistern
      roundRectPath(ctx, 412, 108, 108, 96, 12);
      ctx.fillStyle = '#0D9488';
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
      ctx.fillText('5.100 LÍT', 435, 156);
      ctx.font = 'bold 10px "Be Vietnam Pro", sans-serif';
      ctx.fillText('Nắp lưới kín', 434, 174);

      // Falling Raindrops on Roof
      ctx.strokeStyle = '#0EA5E9';
      ctx.lineWidth = 1.8;
      for (let i = 0; i < 16; i++) {
        const rx = 140 + (i * 14) % 190;
        const ry = 10 + ((tick * 3.4 + i * 19) % 76);
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 3, ry + 10);
        ctx.stroke();
      }

      if (sceneIdx === 0) {
        drawBadgeLabel(ctx, 145, 14, 'V = 30 mm × 200 m² × 0.85 = 5.100 Lít nước mưa!', '#0756A5');
      } else if (sceneIdx === 1) {
        drawBadgeLabel(ctx, 290, 20, 'Phao bóng nổi tự đóng ống tách nước bẩn đầu mùa', '#C2410C');
      } else {
        drawBadgeLabel(ctx, 145, 14, 'Tuần hoàn nước mưa tưới mát vườn trường xanh an toàn', '#15803D');
      }
      break;
    }

    // =========================================================================
    // EPISODE 8: ĐẠI SỨ SỰ SỐNG (70% NƯỚC CƠ THỂ, TIM, THẬN NEPHRON & ONE HEALTH)
    // =========================================================================
    case 8:
    default: {
      const bg = ctx.createLinearGradient(0, 0, w, h);
      bg.addColorStop(0, '#0F172A');
      bg.addColorStop(1, '#0756A5');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      if (sceneIdx === 0) {
        // Human 70% Water Body + Rhythmic Beating 4-Chamber Heart (75 bpm)
        const beat = 1 + Math.sin(tick * 0.22) * 0.08;
        ctx.save();
        ctx.translate(275, 112);
        ctx.scale(beat, beat);
        ctx.fillStyle = '#EF4444';
        ctx.beginPath();
        ctx.arc(-14, -8, 18, 0, Math.PI * 2);
        ctx.arc(14, -8, 18, 0, Math.PI * 2);
        ctx.moveTo(-31, -2);
        ctx.lineTo(0, 34);
        ctx.lineTo(31, -2);
        ctx.fill();
        ctx.restore();
        drawBadgeLabel(ctx, 150, 20, 'Cơ thể người ~70% là nước · Tim bơm huyết tương nuôi tế bào', '#0284C7');
      } else if (sceneIdx === 1) {
        // Kidney Nephron Filtration & 99% Water Reabsorption Loop
        ctx.strokeStyle = '#FACC15';
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.arc(215, 88, 22, 0.4, Math.PI * 1.6); // Bowman's capsule
        ctx.moveTo(235, 88);
        ctx.lineTo(285, 88);
        ctx.lineTo(285, 168); // Loop of Henle descending
        ctx.lineTo(325, 168);
        ctx.lineTo(325, 88);  // Loop of Henle ascending
        ctx.lineTo(395, 88);
        ctx.lineTo(395, 175); // Collecting duct
        ctx.stroke();

        // Glomerulus capillary tuft
        ctx.fillStyle = '#EF4444';
        ctx.beginPath();
        ctx.arc(215, 88, 12, 0, Math.PI * 2);
        ctx.fill();
        drawBadgeLabel(ctx, 150, 20, 'Đơn vị thận (Nephron): Lọc cầu thận & Tái hấp thu ~99% nước', '#0D9488');
      } else {
        // One Health Triad & Life Ambassador Crest
        const nodes = [
          { x: 295, y: 62, col: '#0284C7', label: 'Nguồn nước sạch' },
          { x: 205, y: 156, col: '#16A34A', label: 'Cây trồng xanh' },
          { x: 385, y: 156, col: '#EC4899', label: 'Sức khỏe con người' },
        ];
        ctx.strokeStyle = 'rgba(253, 224, 71, 0.7)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(nodes[0].x, nodes[0].y);
        ctx.lineTo(nodes[1].x, nodes[1].y);
        ctx.lineTo(nodes[2].x, nodes[2].y);
        ctx.closePath();
        ctx.stroke();

        nodes.forEach((nd) => {
          ctx.fillStyle = nd.col;
          ctx.beginPath();
          ctx.arc(nd.x, nd.y, 26, 0, Math.PI * 2);
          ctx.fill();
          drawBadgeLabel(ctx, nd.x - 52, nd.y + 28, nd.label, 'rgba(15,23,42,0.9)');
        });
        drawBadgeLabel(ctx, 155, 14, '🏅 ĐẠI SỨ SỰ SỐNG: Hành động thật – Kết nối thật – Thay đổi thật', '#0D9488');
      }
      break;
    }
  }
}
