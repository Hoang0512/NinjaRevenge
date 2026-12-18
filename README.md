# Ninja Báo Thù – bản cập nhật

## Chạy game
    pip install pygame opencv-python mediapipe
    python main.py
(Sprite đã được tạo sẵn trong assets/. Muốn vẽ lại: `python make_sprites.py`.)

## Điều khiển
Tay trái (webcam): joystick nổi – vị trí đưa tay vào là tâm, dịch tay để đi 8 hướng.
Tay phải: nắm = bắn (dịch nắm tay để chọn 1 trong 8 hướng), xòe = đỡ, ngón cái hướng lên = hồi máu (3), ngón trỏ = lướt (4), dấu V = phân thân (5), ba ngón = hỏa cầu (6).
Bàn phím: WASD đi, ←↑↓→ chọn hướng và bắn, J bắn, Shift đỡ, Space lướt, K dùng kỹ năng, 1-6 chọn kỹ năng, M bật/tắt âm thanh, Esc tạm dừng.

## Chỉnh độ khó / độ nhạy (settings.py)
ENEMY_FIRE_DELAY, ENEMY_PROJECTILE_SPEED, JOY_RADIUS_X/Y, JOY_DEADZONE, AIM_RADIUS, AIM_DEADZONE
Trong game: Menu > CÀI ĐẶT > ĐỘ NHẠY TAY (thấp / vừa / cao).

## Nâng cấp đợt quái & boss (settings.py)
MAX_WAVES (số đợt quái thường trước boss, mặc định 4 – đã giảm từ 8), BOSS_SCALE (độ to boss), BOSS_HP_MULT, BOSS_DAMAGE_MULT,
BOSS_SKILL_RATE (<1 = boss tung chiêu nhiều hơn), BOSS_FIRE_DELAY, BOSS_PROJECTILE_SPEED

## Âm thanh & nhạc nền
- Không cần file ngoài: lần chạy đầu game tự tổng hợp âm thanh vào `assets/audio/` (mất khoảng 10 giây, cần `numpy` – đã có sẵn khi cài opencv/mediapipe). Muốn tạo lại: `python make_audio.py --force`.
- Nhạc nền theo ngữ cảnh: menu/cốt truyện, 3 bài riêng cho 3 màn (vui tươi, hào hùng, trưởng điệu: sáo + đàn koto + kèn đồng + trống taiko), 3 bài boss (nhịp nhanh, kèn đồng + trống dồn dập, giọng thứ hùng vĩ), nhạc kết thúc, nhạc thắng / thua.
- Nhạc có số phiên bản (AUDIO_VERSION trong make_audio.py): khi cập nhật, game tự tạo lại nhạc cũ ở lần chạy sau. File .wav tự chép vào `music/` sẽ bị thay nếu trùng tên, nên muốn giữ hãy sao lưu riêng.
- Hiệu ứng: phi tiêu, trúng đòn, quái chết, bị thương, đỡ đòn, từng kỹ năng, quái bắn, đợt quái mới, boss xuất hiện / báo chiêu / tung chiêu / chết, menu.
- Chỉnh trong game: Menu > CÀI ĐẶT > NHẠC NỀN / ÂM HIỆU ỨNG (tắt / thấp / vừa / cao, ← → để đổi). Phím M tắt/bật nhanh. Nhạc tự nhỏ lại khi tạm dừng.
- Dùng âm thanh riêng: chép file .wav (hoặc .ogg) cùng tên vào `assets/audio/sfx/` hoặc `assets/audio/music/`; game sẽ dùng file đó thay vì tự tạo.
- Chỉnh mức âm lượng: MUSIC_VOLUMES, SFX_VOLUMES trong settings.py. Nếu máy không có thiết bị âm thanh, game vẫn chạy bình thường (không tiếng).

## Boss Hỏa Sơn Quái Thú (màn 3) & màn kết thúc
- Boss mạnh hơn (máu 560 gốc, nhanh hơn), mở dần chiêu theo pha: pha 1 có 4 chiêu, pha 2 có 6, pha 3 đủ 8.
  Chiêu mới: PHUN TRÀO (cột dung nham nổ thành vòng quanh người chơi), SÓNG LỬA (dãy cột lửa chạy về phía bạn, pha 3 có 3 làn),
  NỔ MA THẠCH (vòng đạn lửa tỏa 360°), MƯA LỬA (giọt cuối rơi đúng chỗ bạn vừa đứng), GIÁP MA THẠCH (khiên lửa + sóng đẩy lùi).
  DUNG NHAM giờ để lại vũng nóng chảy tồn tại lâu hơn; CHIÊU CUỐI thêm vòng đạn và được dùng thường xuyên hơn.
- Hiệu ứng: hào quang + tàn lửa quanh boss (mạnh dần theo pha, sáng lên khi gồng chiêu), màn hình rung khi địa chấn / đổi pha / chiêu cuối.
- Hạ boss: cảnh Quái Thú vỡ tan (~3 giây, trắng xóa màn hình) → 5 đoạn kết (nhân vật, kẻ chủ mưu, bình minh) → màn credits có tên và tổng điểm → về menu.
  ESC bỏ qua đoạn kết. Nhạc kết thúc tự tạo (cần chạy lại game, file `ending.wav` sẽ được tạo bổ sung).
- Chỉnh độ khó boss: BOSS_HP_MULT, BOSS_DAMAGE_MULT, BOSS_SKILL_RATE, BOSS_PROJECTILE_SPEED trong settings.py.

## Kỹ năng mới của cả 3 boss
Boss mở dần chiêu theo pha (pha 1: 3 chiêu, pha 2: 5, pha 3: đủ 6; riêng Hỏa Sơn Quái Thú 4 / 6 / 8). CHIÊU CUỐI của mỗi boss đều được tăng thêm.
- Hắc Trúc Kiếm Sĩ: KIẾM VŨ (vòng kiếm khí tỏa 360°, pha 2 thêm vòng xoay lệch, pha 3 thêm vòng thứ ba), BÓNG TRẢM (biến mất, hiện ra sát bạn sau ~0,4 giây rồi chém + phóng loạt kiếm khí; vòng tím cảnh báo chỗ xuất hiện).
- Tuyết Nữ Pháp Sư: BĂNG TRỤ (hàng trụ băng trồi lên từ boss về phía bạn, trụ cuối rơi đúng chỗ bạn đứng; cuồng nộ thành 3 hàng), BĂNG CHẤN (sóng băng lan rộng làm chậm + vòng mảnh băng; cuồng nộ có thêm sóng thứ hai).
- Cảnh báo chiêu hiện ở thanh máu boss như cũ; tên chiêu mới: KIẾM VŨ, BÓNG TRẢM, BĂNG TRỤ, BĂNG CHẤN.
