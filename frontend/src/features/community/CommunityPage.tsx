import React, { useEffect, useState } from 'react';
import { Flag, Heart, MessageSquare, Search, Send, ShieldAlert, ThumbsUp, Upload, Users } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { apiFetch, uploadMediaFile } from '../../services/api';

export const CommunityPage: React.FC = () => {
  const { user, openAuthModal } = useAuth();
  const [posts, setPosts] = useState<any[]>([]);
  const [groupFilter, setGroupFilter] = useState('all');
  const [searchQ, setSearchQ] = useState('');

  // New Post Form
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [classroomGroup, setClassroomGroup] = useState('Cộng đồng chung');
  const [postType, setPostType] = useState('story');
  const [imageUrl, setImageUrl] = useState('');
  const [commentInputs, setCommentInputs] = useState<Record<number, string>>({});

  const loadPosts = () => {
    const params = new URLSearchParams();
    if (groupFilter !== 'all') params.set('classroom_group', groupFilter);
    if (searchQ.trim()) params.set('q', searchQ.trim());
    apiFetch(`/api/community/posts?${params.toString()}`)
      .then((res) => setPosts(res.posts || []))
      .catch(() => {});
  };

  useEffect(() => {
    loadPosts();
  }, [groupFilter, user]);

  const handlePublish = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      openAuthModal('login');
      return;
    }
    await apiFetch('/api/community/posts', {
      method: 'POST',
      body: JSON.stringify({
        title,
        content,
        classroom_group: classroomGroup,
        post_type: postType,
        image_url: imageUrl || undefined,
      }),
    });
    setTitle('');
    setContent('');
    setImageUrl('');
    loadPosts();
  };

  const handleReact = async (postId: number, kind: 'like' | 'vote') => {
    if (!user) return openAuthModal('login');
    await apiFetch(`/api/community/posts/${postId}/react?kind=${kind}`, { method: 'POST' });
    loadPosts();
  };

  const handleComment = async (postId: number) => {
    if (!user) return openAuthModal('login');
    const txt = (commentInputs[postId] || '').trim();
    if (!txt) return;
    await apiFetch(`/api/community/posts/${postId}/comments`, {
      method: 'POST',
      body: JSON.stringify({ content: txt }),
    });
    setCommentInputs((p) => ({ ...p, [postId]: '' }));
    loadPosts();
  };

  const handleReport = async (postId: number) => {
    if (!user) return openAuthModal('login');
    await apiFetch(`/api/community/posts/${postId}/report`, { method: 'POST' });
    loadPosts();
  };

  const handleModerate = async (postId: number, status: string) => {
    await apiFetch(`/api/community/posts/${postId}/moderate`, {
      method: 'POST',
      body: JSON.stringify({ moderation_status: status, moderation_note: 'Kiểm duyệt bởi Giáo viên' }),
    });
    loadPosts();
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left Sidebar: STEM Class Groups & Safety Policy */}
      <div className="lg:col-span-4 space-y-4">
        <div className="aqua-card p-5 space-y-3">
          <h1 className="text-lg font-extrabold text-water-deep flex items-center gap-2">
            <Users className="w-5 h-5 text-water-green" />
            <span>Cộng đồng Xanh & Nhóm STEM</span>
          </h1>
          <p className="text-xs text-slate-600">
            Không gian học tập an toàn có giáo viên đồng hành. Hệ thống không bật nhắn tin riêng không giám sát và tự động ẩn dữ liệu vị trí cá nhân.
          </p>

          <div className="space-y-1.5 text-xs font-bold">
            {['all', 'Cộng đồng chung', 'Nhóm STEM 8A1', 'Nhóm STEM 9A2', 'CLB Môi trường Trường'].map((g) => (
              <button
                key={g}
                onClick={() => setGroupFilter(g)}
                className={`w-full text-left px-3.5 py-2 rounded-xl transition ${
                  groupFilter === g ? 'bg-water-deep text-white' : 'bg-sky-50 text-water-ink hover:bg-sky-100'
                }`}
              >
                🌱 {g === 'all' ? 'Tất cả nhóm cộng đồng' : g}
              </button>
            ))}
          </div>
        </div>

        {/* Create Post Form */}
        <form onSubmit={handlePublish} className="aqua-card p-5 space-y-3 text-xs">
          <h2 className="font-extrabold text-sm text-water-deep">✍️ Chia sẻ dự án STEM / Sáng kiến tiết kiệm nước</h2>
          <div className="grid grid-cols-2 gap-2">
            <select
              value={classroomGroup}
              onChange={(e) => setClassroomGroup(e.target.value)}
              className="px-2.5 py-2 rounded-xl border border-slate-200 bg-white font-semibold"
            >
              <option value="Cộng đồng chung">Cộng đồng chung</option>
              <option value="Nhóm STEM 8A1">Nhóm STEM 8A1</option>
              <option value="Nhóm STEM 9A2">Nhóm STEM 9A2</option>
              <option value="CLB Môi trường Trường">CLB Môi trường Trường</option>
            </select>
            <select
              value={postType}
              onChange={(e) => setPostType(e.target.value)}
              className="px-2.5 py-2 rounded-xl border border-slate-200 bg-white font-semibold"
            >
              <option value="story">Hoạt động xanh</option>
              <option value="stem_project">Dự án STEM</option>
              <option value="water_tip">Mẹo tiết kiệm nước</option>
              <option value="initiative_vote">Sáng kiến bình chọn</option>
            </select>
          </div>
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Tiêu đề bài chia sẻ hoặc sáng kiến..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />
          <textarea
            rows={3}
            required
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Mô tả cách thực hiện, vật liệu tái chế và số lít nước tiết kiệm được..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />
          <label className="p-2.5 rounded-xl border border-dashed border-sky-300 bg-sky-50/50 cursor-pointer flex items-center gap-2">
            <Upload className="w-4 h-4 text-water-bright" />
            <span>{imageUrl ? '✓ Đã đính kèm hình minh họa' : 'Đính kèm ảnh sản phẩm STEM'}</span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (f) setImageUrl((await uploadMediaFile(f)).url);
              }}
            />
          </label>
          <button
            type="submit"
            className="w-full py-2.5 rounded-xl bg-water-green text-white font-extrabold hover:bg-emerald-600"
          >
            Đăng chia sẻ lên Cộng đồng xanh
          </button>
        </form>
      </div>

      {/* Right Feed */}
      <div className="lg:col-span-8 space-y-4">
        <div className="aqua-card p-3.5 flex items-center gap-2">
          <input
            type="text"
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
            placeholder="Tìm kiếm sáng kiến, dự án lọc nước, mẹo tiết kiệm nước..."
            className="flex-1 px-3.5 py-2 rounded-xl border border-slate-200 text-xs"
          />
          <button
            onClick={loadPosts}
            className="px-4 py-2 rounded-xl bg-water-deep text-white font-bold text-xs inline-flex items-center gap-1.5"
          >
            <Search className="w-3.5 h-3.5" /> Tìm
          </button>
        </div>

        {posts.map((p) => (
          <article key={p.id} className="aqua-card p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="inline-block px-2.5 py-0.5 rounded-full bg-sky-50 text-water-deep font-bold text-[11px] border border-sky-200 mr-2">
                  {p.classroom_group}
                </span>
                <span className="text-xs font-bold text-water-green uppercase">{p.post_type}</span>
                <h3 className="font-extrabold text-base text-water-ink mt-1">{p.title}</h3>
                <div className="text-[11px] text-slate-500">
                  Đăng bởi <strong>{p.author_name}</strong> {p.class_name ? `(${p.class_name})` : ''}
                </div>
              </div>
              {user && (user.role === 'teacher' || user.role === 'admin') && (
                <div className="flex items-center gap-1 text-[11px]">
                  <button
                    onClick={() => handleModerate(p.id, p.moderation_status === 'hidden' ? 'visible' : 'hidden')}
                    className="px-2 py-1 rounded-lg bg-amber-50 text-amber-800 border border-amber-200 font-bold"
                  >
                    {p.moderation_status === 'hidden' ? 'Hiện lại' : 'Ẩn bài'}
                  </button>
                  <button
                    onClick={() => handleModerate(p.id, 'delete')}
                    className="px-2 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 font-bold"
                  >
                    Xóa
                  </button>
                </div>
              )}
            </div>

            <p className="text-xs sm:text-sm text-slate-700 leading-relaxed whitespace-pre-line">{p.content}</p>

            {p.image_url && (
              <img
                src={p.image_url}
                alt={p.title}
                className="w-full max-h-72 object-cover rounded-2xl border border-sky-100"
              />
            )}

            <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleReact(p.id, 'like')}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-50 text-rose-600 font-bold hover:bg-rose-100"
                >
                  <Heart className="w-3.5 h-3.5" /> Thả tim ({p.reactions_count})
                </button>
                <button
                  onClick={() => handleReact(p.id, 'vote')}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 text-emerald-700 font-bold hover:bg-emerald-100"
                >
                  <ThumbsUp className="w-3.5 h-3.5" /> Bình chọn sáng kiến ({p.votes_count})
                </button>
                <span className="inline-flex items-center gap-1 text-slate-500 px-2">
                  <MessageSquare className="w-3.5 h-3.5" /> {p.comments_count} bình luận
                </span>
              </div>

              <button
                onClick={() => handleReport(p.id)}
                className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-rose-600"
              >
                <Flag className="w-3 h-3" /> Báo cáo ({p.reported_count})
              </button>
            </div>

            {/* Comments */}
            <div className="bg-sky-50/50 rounded-2xl p-3 space-y-2 text-xs">
              {(p.comments || []).map((c: any) => (
                <div key={c.id} className="bg-white p-2 rounded-xl border border-sky-100">
                  <strong className="text-water-deep">{c.author_name}:</strong>{' '}
                  <span className="text-slate-700">{c.content}</span>
                </div>
              ))}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={commentInputs[p.id] || ''}
                  onChange={(e) => setCommentInputs((prev) => ({ ...prev, [p.id]: e.target.value }))}
                  placeholder="Viết bình luận trao đổi học thuật tích cực..."
                  className="flex-1 px-3 py-1.5 rounded-xl border border-slate-200 bg-white"
                />
                <button
                  onClick={() => handleComment(p.id)}
                  className="px-3 py-1.5 rounded-xl bg-water-bright text-white font-bold inline-flex items-center gap-1"
                >
                  <Send className="w-3.5 h-3.5" /> Gửi
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
};
