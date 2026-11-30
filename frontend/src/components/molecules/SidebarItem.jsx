import { NavLink } from 'react-router-dom'
import Icon from '../atoms/Icon.jsx'
import './AdminMolecules.css'

/** Admin nav link. Active state comes from the router, so the URL stays the source of truth. */
export default function SidebarItem({ to, icon, label }) {
  return (
    <NavLink to={to} className={({ isActive }) => `sidebar-item ${isActive ? 'sidebar-item--active' : ''}`}>
      <Icon name={icon} size={20} />
      {label}
    </NavLink>
  )
}
