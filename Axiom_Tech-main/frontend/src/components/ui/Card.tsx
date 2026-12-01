import React from 'react'

interface CardProps {
  title?: React.ReactNode
  subtitle?: string
  action?: React.ReactNode
  children: React.ReactNode
  className?: string
  bodyClassName?: string
  variant?: 'default' | 'ai'
}

export function Card({
  title,
  subtitle,
  action,
  children,
  className = '',
  bodyClassName = 'p-5',
  variant = 'default',
}: CardProps) {
  const surfaceClass =
    variant === 'ai'
      ? 'bg-gradient-to-br from-[#FFF4F0] via-[#FFF8F5] to-white border-[#FBD9CD]'
      : 'bg-white border-[#E8E8E4]'

  return (
    <div
      className={`animate-card-enter rounded-2xl border shadow-[0_1px_2px_rgba(20,20,19,0.03)] transition-all duration-200 ease-out hover:shadow-[0_6px_20px_rgba(20,20,19,0.06)] ${surfaceClass} ${className}`}
    >
      {(title || subtitle || action) && (
        <div className="px-5 py-4 border-b border-[#F0F0EC] flex flex-wrap items-center justify-between gap-3">
          <div>
            {title && (
              <h3 className="text-sm font-semibold text-[#141413] flex items-center gap-2 tracking-tight">
                {title}
              </h3>
            )}
            {subtitle && <p className="text-xs text-[#73736E] mt-0.5">{subtitle}</p>}
          </div>
          {action && <div className="flex items-center gap-2">{action}</div>}
        </div>
      )}
      <div className={bodyClassName}>{children}</div>
    </div>
  )
}
