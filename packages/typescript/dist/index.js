export function flow(_label, target, _metadata) {
    return target;
}
export function step(_label, target, _metadata) {
    return target;
}
export function branch(_label, condition, _metadata) {
    return Boolean(condition);
}
export function loop(_label, iterable, _metadata) {
    return iterable;
}
