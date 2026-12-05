import Button from '../atoms/Button.jsx'
import Icon from '../atoms/Icon.jsx'
import ThemeToggle from '../atoms/ThemeToggle.jsx'
import SidebarItem from '../molecules/SidebarItem.jsx'
import './AdminShell.css'

/** Ink sidebar: brand, nav items, signed-in user. items: [{ to, icon, label }] */
export default function AdminSidebar({ brand, subtitle, items, user, logoutLabel, onLogout, navLabel, themeLabels }) {
  return (
    <aside className="admin-sidebar">
      <div className="admin-sidebar__brand">
        <span className="admin-sidebar__logo">
          <Icon name="pill" size={22} />
        </span>
        <div>
          <p className="admin-sidebar__name">{brand}</p>
          <p className="admin-sidebar__subtitle">{subtitle}</p>
        </div>
        {themeLabels && (
          <ThemeToggle labels={themeLabels} variant="text" size="s" className="admin-sidebar__logout admin-sidebar__theme" />
        )}
      </div>
      <nav className="admin-sidebar__nav" aria-label={navLabel}>
        {items.map((item) => (
          <SidebarItem key={item.to} {...item} />
        ))}
      </nav>
      {user && (
        <div className="admin-sidebar__user">
          <span className="admin-sidebar__avatar">{user.initials}</span>
          <div className="admin-sidebar__who">
            <p className="admin-sidebar__user-name">{user.name}</p>
            <p className="admin-sidebar__user-role">{user.role}</p>
          </div>
          <Button variant="text" size="s" icon="logout" iconOnly label={logoutLabel} onClick={onLogout} className="admin-sidebar__logout" />
        </div>
      )}
    </aside>
  )
}
