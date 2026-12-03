import nirby from '../../../design/icon-light.svg'

const artwork = import.meta.glob<string>('../../../design/avatars/*.svg', {
  eager: true,
  import: 'default',
  query: '?url',
})

export default function AvatarIcon({ slug, size = 48 }: { slug?: string; size?: number }) {
  const src = artwork[`../../../design/avatars/${slug}.svg`] ?? nirby
  return <img className="avatar-icon" src={src} width={size} height={size} alt="" />
}
