<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">用户管理</h1>
        <p class="page-desc">
          点击用户名查看密钥、余额流水、调用记录和邀请记录，点铅笔可设置用户别名；支持按标签筛选、为单个或多个用户设置多个标签，或勾选后批量移到不活跃。
        </p>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="tabs">
          <button class="tab" :class="{ active: !archived }" @click="setArchived(false)">用户列表</button>
          <button class="tab" :class="{ active: archived }" @click="setArchived(true)">不活跃用户</button>
        </div>
        <div class="row wrap header-actions">
          <div v-if="selected.length" class="row batch-bar">
            <span class="muted">已选 {{ selected.length }} 位</span>
            <button type="button" class="btn btn-sm" :disabled="saving" @click="archiveSelected">
              <Icon name="archive" :size="15" />{{ archived ? '移回用户列表' : '移到不活跃' }}
            </button>
            <button type="button" class="btn btn-sm" :disabled="saving" @click="openTagging">
              <Icon name="tag" :size="15" />设置标签
            </button>
            <button type="button" class="btn btn-sm btn-ghost" @click="selectAll(false)">取消选择</button>
          </div>
          <SelectMenu
            v-model="tagFilter"
            :options="tagOptions"
            class="input-sm tag-filter"
            label="按标签筛选"
            @change="users.load(1)"
          />
          <SearchInput
            v-model="q"
            placeholder="搜索用户名、别名、邮箱或标签，回车确认"
            label="搜索用户"
            style="width: 300px"
            @search="users.load(1)"
          />
        </div>
      </div>
      <div v-if="users.loading && !users.items.length" class="card-body stack" style="gap: 10px">
        <div v-for="i in 6" :key="i" class="skeleton" style="height: 34px" />
      </div>
      <EmptyState
        v-else-if="!users.items.length"
        icon="users"
        :title="archived ? '没有不活跃用户' : '没有找到用户'"
        :desc="emptyDesc"
      />
      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th class="select-col">
                <input
                  type="checkbox"
                  :checked="allSelected"
                  :indeterminate="selected.length > 0 && !allSelected"
                  :disabled="!selectableIds.length"
                  aria-label="选择本页全部用户"
                  @change="selectAll($event.target.checked)"
                />
              </th>
              <th>用户</th>
              <th class="right"><SortButton field="balance" :sort="sort" @sort="setSort">余额</SortButton></th>
              <th class="right">
                <SortButton field="recharge" :sort="sort" @sort="setSort">充值</SortButton> /
                <SortButton field="spent" :sort="sort" @sort="setSort">消费</SortButton>
              </th>
              <th><SortButton field="last_used" :sort="sort" @sort="setSort">最近调用</SortButton></th>
              <th>
                <SortButton field="created" :sort="sort" @sort="setSort">注册</SortButton> /
                <SortButton field="last_active" :sort="sort" @sort="setSort">最近活跃</SortButton>
              </th>
              <th class="actions">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in users.items" :key="u.id">
              <td class="select-col">
                <input
                  v-if="u.role !== Role.ADMIN"
                  v-model="selected"
                  type="checkbox"
                  :value="u.id"
                  :aria-label="`选择 ${u.username}`"
                />
              </td>
              <td class="nowrap">
                <div class="stack" style="gap: 6px">
                  <div class="row">
                    <button
                      type="button"
                      class="link-btn cell-main user-link"
                      :aria-label="`查看 ${u.username} 的详情`"
                      @click="openDetail(u)"
                    >
                      {{ u.username }}
                    </button>
                    <RoleIcon v-if="u.role !== Role.USER" :role="u.role" />
                    <UserAlias :user="u" @saved="users.load()" />
                    <div v-if="u.tags?.length" class="user-tags">
                      <button
                        v-for="tagName in u.tags"
                        :key="tagName"
                        type="button"
                        class="badge plain tag-badge"
                        :class="tagBadgeClass(tagName)"
                        :title="`标签：${tagName}（点击筛选）`"
                        @click="toggleTagFilter(tagName)"
                      >
                        <Icon name="tag" :size="12" />{{ tagName }}
                      </button>
                    </div>
                    <StatusBadge v-if="u.status !== UserStatus.ACTIVE" :map="USER_STATUSES" :value="u.status" />
                  </div>
                  <div class="row cell-sub user-meta">
                    <span class="num">#{{ u.id }}</span>
                    <span>{{ u.email || '未填写邮箱' }}</span>
                  </div>
                </div>
              </td>
              <td class="right num nowrap" :class="{ 'text-danger': u.balance <= 0 }">
                <b>{{ money(u.balance) }}</b>
              </td>
              <td class="right num nowrap">
                <div class="text-success">+{{ money(u.total_recharge) }}</div>
                <div class="cell-sub">-{{ money(u.total_spent) }}</div>
              </td>
              <td class="nowrap">
                <span v-if="u.last_used_at" :title="dateTime(u.last_used_at)">{{ relative(u.last_used_at) }}</span>
                <span v-else class="faint">从未调用</span>
              </td>
              <td class="nowrap">
                <div>{{ date(u.created_at) }}</div>
                <div class="cell-sub" :title="u.last_active_at ? dateTime(u.last_active_at) : ''">
                  {{ u.last_active_at ? `${relative(u.last_active_at)}活跃` : '从未活跃' }}
                </div>
              </td>
              <td class="actions">
                <button class="link-btn" @click="adjusting = u">调整余额</button>
                <button
                  v-if="u.id !== sessionStore.user?.id"
                  class="link-btn more"
                  @click="openMenu($event, u)"
                >
                  更多<Icon name="chevron-down" :size="13" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="users.total" class="card-footer">
        <Pagination :page="users.page" :total="users.total" :page-size="users.page_size" @change="users.load" />
      </div>
    </div>

    <Teleport to="body">
      <div v-if="menu.open" ref="menuPanel" class="dropdown-menu" :style="menu.style" role="menu">
        <button
          v-if="menuUser.role !== Role.ADMIN"
          class="dropdown-item"
          @click="openUserTagging(menuUser)"
        >
          <Icon name="tag" :size="15" />设置标签
        </button>
        <button
          class="dropdown-item"
          :class="{ danger: menuUser.status === UserStatus.ACTIVE }"
          @click="toggleStatus(menuUser)"
        >
          <Icon :name="menuUser.status === UserStatus.ACTIVE ? 'lock' : 'check-circle'" :size="15" />
          {{ menuUser.status === UserStatus.ACTIVE ? '禁用账号' : '启用账号' }}
        </button>
        <button class="dropdown-item" @click="openReset(menuUser)"><Icon name="key" :size="15" />重置密码</button>
      </div>
    </Teleport>

    <UserDetailModal
      v-if="detailUser"
      :key="detailUser.id"
      :user="detailUser"
      @close="detailUser = null"
      @deleted="users.load()"
    />
    <UserBalanceModal v-if="adjusting" :user="adjusting" @close="adjusting = null" @saved="users.load()" />
    <UserPasswordModal v-if="resetting" :user="resetting" @close="resetting = null" />
    <UserTagModal v-if="tagging" :users="tagging" :tags="tags" @close="tagging = null" @saved="afterTagging" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import EmptyState from '@/components/base/EmptyState.vue'
import Icon from '@/components/base/Icon.vue'
import Pagination from '@/components/base/Pagination.vue'
import SearchInput from '@/components/base/SearchInput.vue'
import SelectMenu from '@/components/base/SelectMenu.vue'
import SortButton from '@/components/base/SortButton.vue'
import StatusBadge from '@/components/base/StatusBadge.vue'
import RoleIcon from '@/components/admin/users/RoleIcon.vue'
import UserAlias from '@/components/admin/users/UserAlias.vue'
import UserBalanceModal from '@/components/admin/users/UserBalanceModal.vue'
import UserDetailModal from '@/components/admin/users/UserDetailModal.vue'
import UserPasswordModal from '@/components/admin/users/UserPasswordModal.vue'
import UserTagModal from '@/components/admin/users/UserTagModal.vue'
import { accountsApi } from '@/api/accounts'
import { usePagedList } from '@/composables/usePagedList'
import { usePopover } from '@/composables/usePopover'
import { useRowSelection } from '@/composables/useRowSelection'
import { Role, USER_STATUSES, UserStatus } from '@/constants'
import { sessionStore } from '@/stores'
import { date, dateTime, money, relative } from '@/utils/format'
import { toast } from '@/toast'

// Administrator-only user management view with multi-tag assignment, filtering and batch archiving.
const q = ref('')
const tagFilter = ref('')
const tags = ref([])
const archived = ref(false)
const sort = reactive({ key: 'last_used', desc: true })
const users = usePagedList(accountsApi.adminListUsers, () => ({
  q: q.value,
  tag: tagFilter.value,
  archived: archived.value ? 1 : '',
  sort: sort.key,
  order: sort.desc ? 'desc' : 'asc',
}))
const tagOptions = computed(() => [
  { value: '', label: '全部标签' },
  ...tags.value.map((t) => ({ value: t.tag, label: t.tag })),
])
const emptyDesc = computed(() =>
  archived.value ? '在用户列表中勾选用户后点击“移到不活跃”即可移入' : '',
)
// Only regular users can be selected; administrators belong to no tag group.
const selectableIds = computed(() => users.items.filter((u) => u.role !== Role.ADMIN).map((u) => u.id))
const { selected, allSelected, selectAll } = useRowSelection(selectableIds)
const saving = ref(false) // archiving the selection
// What each dialog works on; a dialog is mounted only while it has something.
const detailUser = ref(null)
const adjusting = ref(null)
const resetting = ref(null)
const tagging = ref(null) // the selected user objects being tagged

// The table scrolls horizontally, so the row menu is teleported and placed by its button.
const menuPanel = ref(null)
const menuUser = ref(null)
const menu = usePopover({
  panel: menuPanel,
  place: (rect) => ({
    position: 'fixed',
    top: `${rect.bottom + 6}px`,
    left: `${Math.max(8, rect.right - 160)}px`,
    right: 'auto',
    minWidth: '160px',
  }),
})
function openMenu(event, u) {
  menuUser.value = u
  menu.toggle(event)
}

function setSort(key) {
  if (sort.key === key) sort.desc = !sort.desc
  else Object.assign(sort, { key, desc: true })
  users.load(1)
}

// Rows moved out of this tab shrink the list, so stay within the pages that remain.
function pageAfterRemoving(count) {
  return Math.min(users.page, Math.max(1, Math.ceil((users.total - count) / users.page_size)))
}

async function archiveSelected() {
  if (saving.value || !selected.value.length) return
  const value = !archived.value
  const page = pageAfterRemoving(selected.value.length)
  saving.value = true
  try {
    const { updated } = await accountsApi.adminArchiveUsers({ ids: selected.value, archived: value })
    toast.success(value ? `已将 ${updated} 位用户移到不活跃` : `已将 ${updated} 位用户移回用户列表`)
    selectAll(false)
    await users.load(page)
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

function openDetail(u) {
  menu.close()
  detailUser.value = u
}

function openReset(u) {
  menu.close()
  resetting.value = u
}

function tagBadgeClass(tagName) {
  return tagFilter.value && tagFilter.value.toLowerCase() === tagName.toLowerCase() ? 'badge-accent' : ''
}

function toggleTagFilter(tagName) {
  tagFilter.value = tagFilter.value.toLowerCase() === tagName.toLowerCase() ? '' : tagName
  users.load(1)
}

async function loadTags() {
  try {
    tags.value = (await accountsApi.adminListTags()).items
  } catch {
    tags.value = []
  }
}

function openTagging() {
  tagging.value = users.items.filter((u) => selected.value.includes(u.id))
}

function openUserTagging(u) {
  menu.close()
  tagging.value = [u]
}

// Tagged users leave the selection, as after archiving.
async function afterTagging() {
  selectAll(false)
  await loadTags()
  if (tagFilter.value && !tags.value.some((t) => t.tag.toLowerCase() === tagFilter.value.toLowerCase())) {
    tagFilter.value = ''
  }
  await users.load(tagFilter.value ? 1 : users.page)
}

function setArchived(value) {
  if (archived.value === value) return
  menu.close()
  archived.value = value
  users.items = []
  users.load(1)
}

async function runMenuAction(request, message) {
  menu.close()
  try {
    await request()
    toast.success(message)
    await users.load()
  } catch (e) {
    toast.error(e.message)
  }
}
function toggleStatus(u) {
  const status = u.status === UserStatus.ACTIVE ? UserStatus.BANNED : UserStatus.ACTIVE
  runMenuAction(
    () => accountsApi.adminSetUserStatus(u.id, { status }),
    status === UserStatus.ACTIVE ? '已启用' : '已禁用，该用户的密钥将停止工作',
  )
}

onMounted(() => {
  users.load(1)
  loadTags()
})
</script>

<style scoped>
.user-link {
  color: var(--text);
}
.user-link:hover {
  color: var(--accent);
}
.user-meta > * + * {
  padding-left: 8px;
  border-left: 1px solid var(--border-strong);
}
.select-col {
  width: 1%;
  padding-right: 0;
}
.select-col input {
  display: block;
  accent-color: var(--accent);
  cursor: pointer;
}
/* The batch actions and the search keep to the right, with or without the tabs on the left. */
.header-actions {
  gap: 12px;
  margin-left: auto;
}
.header-actions :deep(.tag-filter) {
  width: auto;
  min-width: 120px;
}
.user-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  max-width: 320px;
}
.tag-badge {
  border: 0;
  font-family: inherit;
  cursor: pointer;
}
.tag-badge:hover {
  filter: brightness(0.96);
}
.tag-badge:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.batch-bar {
  gap: 8px;
}
.more {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  margin-left: 12px;
}
</style>
