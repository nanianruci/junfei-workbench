import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectMfaTree} from './ziniao_mfa.mjs';
const origin='https://sellercentral.amazon.com';
const tree=[
 '1 document (文档) 两步验证 Value: '+origin+'/ap/mfa ID: RootWebArea',
 '2 text field (编辑) 输入验证码 Value: 123456 ID: auth-mfa-otpcode',
 '3 button (按钮) 登录 ID: auth-signin-button',
 '4 text (文本) 紫鸟验证码服务',
 '5 hyperlink (链接) 重新获取验证码',
].join('\n');
test('expired code selects current refresh control without exposing OTP',()=>{
 const result=inspectMfaTree(tree,origin);
 assert.equal(result.refresh,5);
 assert.equal(result.login,3);
 assert.equal(result.servicePresent,true);
 assert.equal(JSON.stringify(result).includes('123456'),false);
});
test('other origin and duplicate controls are rejected',()=>{
 assert.throws(()=>inspectMfaTree(tree.replace(origin,'https://untrusted.example'),origin));
 assert.throws(()=>inspectMfaTree(tree+'\n6 hyperlink (链接) 重新获取验证码',origin));
});
