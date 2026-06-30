export type AnyFunction = (...args: any[]) => any
export type FlowmarkLevel = 'core' | 'support' | 'detail' | 'utility' | 'external'
export type FlowmarkMetadata = {
  level?: FlowmarkLevel
  tags?: string[]
}

export function flow<TTarget extends AnyFunction>(
  _label: string,
  target: TTarget,
  _metadata?: FlowmarkMetadata
): TTarget {
  return target
}

export function step<TTarget extends AnyFunction>(
  _label: string,
  target: TTarget,
  _metadata?: FlowmarkMetadata
): TTarget {
  return target
}

export function branch(
  _label: string,
  condition: unknown,
  _metadata?: FlowmarkMetadata
): boolean {
  return Boolean(condition)
}

export function loop<T>(
  _label: string,
  iterable: T,
  _metadata?: FlowmarkMetadata
): T {
  return iterable
}
